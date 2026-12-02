// In-process MiniZinc driver. `run` is equivalent to invoking the `minizinc`
// executable: same arguments, same stdout/stderr text, same exit code.

#include <nanobind/nanobind.h>
#include <nanobind/stl/optional.h>
#include <nanobind/stl/string.h>
#include <nanobind/stl/vector.h>

#include <minizinc/config.hh>
#include <minizinc/exception.hh>
#include <minizinc/file_utils.hh>
#include <minizinc/process.hh>
#include <minizinc/solns2out.hh>
#include <minizinc/solver.hh>
#include <minizinc/solvers/nl/nl_solreader.hh>
#include <minizinc/timer.hh>
#include <minizinc/utils.hh>

#ifdef _WIN32
#include <process.h>
#include <windows.h>
#else
#include <pthread.h>
#include <csignal>
#endif

#include <algorithm>
#include <atomic>
#include <chrono>
#include <condition_variable>
#include <cstdint>
#include <exception>
#include <functional>
#include <mutex>
#include <optional>
#include <ostream>
#include <stdexcept>
#include <streambuf>
#include <string>
#include <string_view>
#include <thread>
#include <vector>

namespace nb = nanobind;

namespace {

// Exit code of a cancelled run, as asyncio reports a process ended by SIGTERM.
constexpr int CANCELLED = -15;

// Splits a stream into lines and hands each one (with its '\n') to a sink.
class LineBuf : public std::streambuf {
public:
    using Sink = std::function<void(std::string_view)>;
    explicit LineBuf(Sink sink) : _sink(std::move(sink)) {}

    // Emits a trailing line that has no '\n'.
    void finish() {
        if (!_buf.empty()) {
            _sink(_buf);
            _buf.clear();
        }
    }

protected:
    int_type overflow(int_type ch) override {
        if (!traits_type::eq_int_type(ch, traits_type::eof())) {
            put(traits_type::to_char_type(ch));
        }
        return traits_type::not_eof(ch);
    }

    std::streamsize xsputn(const char* s, std::streamsize n) override {
        for (std::streamsize i = 0; i < n; ++i) {
            put(s[i]);
        }
        return n;
    }

private:
    void put(char c) {
        _buf.push_back(c);
        if (c == '\n') {
            _sink(_buf);
            _buf.clear();
        }
    }

    Sink _sink;
    std::string _buf;
};

nb::str decode(std::string_view s) {
    // Solver output is not guaranteed to be valid UTF-8.
    PyObject* o = PyUnicode_DecodeUTF8(s.data(), static_cast<Py_ssize_t>(s.size()), "replace");
    if (o == nullptr) {
        throw nb::python_error();
    }
    return nb::steal<nb::str>(o);
}

// Requests that a run stop. Safe to call from any thread.
struct CancelToken {
    std::atomic<bool> requested{false};
};

#ifndef _WIN32
// Reads and sets the flags that libminizinc's solver-process signal handler
// sets. They are protected statics, one set per Process instantiation.
template <class S2O>
struct ProcessFlags : MiniZinc::Process<S2O> {
    static bool interrupted() { return MiniZinc::Process<S2O>::hadInterrupt; }
    static void terminate() { MiniZinc::Process<S2O>::hadTerm = true; }
};
using FlagsOut = ProcessFlags<MiniZinc::Solns2Out>;
using FlagsLog = ProcessFlags<MiniZinc::Solns2Log>;
using FlagsNL = ProcessFlags<MiniZinc::NLSolns2Out>;

// While a solver process runs, libminizinc blocks in select() with its own
// SIGINT/SIGTERM handler installed. A signal sent to the process may land on
// another thread, which sets the flag but leaves select() blocked. The watcher
// sets the termination flag on cancel and wakes the run thread with a no-op
// SIGURG so it sees the flags.
class Watcher {
public:
    Watcher(CancelToken* token, MiniZinc::Flattener& flt)
        : _target(pthread_self()), _token(token), _flt(flt) {
        struct sigaction sa {};
        sa.sa_handler = [](int) {};
        sigemptyset(&sa.sa_mask);
        sa.sa_flags = 0;  // no SA_RESTART: select() must return EINTR
        sigaction(SIGURG, &sa, &_oldUrg);
        sigaction(SIGTERM, nullptr, &_baseTerm);
        _thread = std::thread([this] { loop(); });
    }

    ~Watcher() {
        {
            std::lock_guard<std::mutex> lock(_mutex);
            _done = true;
        }
        _cv.notify_all();
        _thread.join();
        sigaction(SIGURG, &_oldUrg, nullptr);
    }

    Watcher(const Watcher&) = delete;
    Watcher& operator=(const Watcher&) = delete;

private:
    // libminizinc's handler is installed only around a solver process.
    bool solverRunning() const {
        struct sigaction cur {};
        sigaction(SIGTERM, nullptr, &cur);
        return cur.sa_handler != _baseTerm.sa_handler;
    }

    void loop() {
        std::unique_lock<std::mutex> lock(_mutex);
        while (!_cv.wait_for(lock, std::chrono::milliseconds(20), [this] { return _done; })) {
            bool cancel = _token != nullptr && _token->requested;
            if (cancel) {
                // Compilation throws Timeout at its next step, which
                // MznSolver::run reports as UNKNOWN. Its --time-limit timer
                // thread does the same.
                _flt.cancel();
            }
            if (!solverRunning()) {
                continue;
            }
            bool wake = FlagsOut::interrupted() || FlagsLog::interrupted() || FlagsNL::interrupted();
            if (cancel) {
                FlagsOut::terminate();
                FlagsLog::terminate();
                FlagsNL::terminate();
                wake = true;
            }
            if (wake) {
                pthread_kill(_target, SIGURG);
            }
        }
    }

    pthread_t _target;
    CancelToken* _token;
    MiniZinc::Flattener& _flt;
    struct sigaction _oldUrg {};
    struct sigaction _baseTerm {};
    std::mutex _mutex;
    std::condition_variable _cv;
    bool _done = false;
    std::thread _thread;
};
#else
// Windows: libminizinc stops solvers through console control events, which
// are not wired up here. Cancellation stops compilation only.
class Watcher {
public:
    Watcher(CancelToken* token, MiniZinc::Flattener& flt) : _token(token), _flt(flt) {
        _thread = std::thread([this] { loop(); });
    }
    ~Watcher() {
        {
            std::lock_guard<std::mutex> lock(_mutex);
            _done = true;
        }
        _cv.notify_all();
        _thread.join();
    }
    Watcher(const Watcher&) = delete;
    Watcher& operator=(const Watcher&) = delete;

private:
    void loop() {
        std::unique_lock<std::mutex> lock(_mutex);
        while (!_cv.wait_for(lock, std::chrono::milliseconds(20), [this] { return _done; })) {
            if (_token != nullptr && _token->requested) {
                _flt.cancel();
            }
        }
    }
    CancelToken* _token;
    MiniZinc::Flattener& _flt;
    std::mutex _mutex;
    std::condition_variable _cv;
    bool _done = false;
    std::thread _thread;
};
#endif

// Lowest address of the calling thread's stack, or 0 if unknown.
std::uintptr_t stack_low() {
#if defined(_WIN32)
    MEMORY_BASIC_INFORMATION mbi;
    VirtualQuery(&mbi, &mbi, sizeof(mbi));
    return reinterpret_cast<std::uintptr_t>(mbi.AllocationBase);
#elif defined(__APPLE__)
    pthread_t self = pthread_self();
    auto top = reinterpret_cast<std::uintptr_t>(pthread_get_stackaddr_np(self));
    return top - pthread_get_stacksize_np(self);
#else
    pthread_attr_t attr;
    if (pthread_getattr_np(pthread_self(), &attr) != 0) {
        return 0;
    }
    void* addr = nullptr;
    size_t size = 0;
    pthread_attr_getstack(&attr, &addr, &size);
    pthread_attr_destroy(&attr);
    return reinterpret_cast<std::uintptr_t>(addr);
#endif
}

// Sets libminizinc's stack guard for the calling thread: deep recursion in a
// model raises an error instead of overflowing the stack. The CLI catches the
// overflow with a SIGSEGV handler instead, which cannot be used in-process.
class StackGuard {
public:
    StackGuard() {
        constexpr std::uintptr_t margin = 256 * 1024;  // for frames between checks
        std::uintptr_t low = stack_low();
        char here;
        auto sp = reinterpret_cast<std::uintptr_t>(&here);
        if (low != 0 && sp > low) {
            MiniZinc::stack_limit = low + std::min(margin, (sp - low) / 2);
        }
    }
    ~StackGuard() { MiniZinc::stack_limit = 0; }
    StackGuard(const StackGuard&) = delete;
    StackGuard& operator=(const StackGuard&) = delete;
};

// The flattener dereferences OverflowHandler state that only install()
// creates. install() also takes over SIGSEGV for the whole process, so the
// previous handler and alternate stack are put back.
void init_overflow_handler() {
#ifdef _WIN32
    MiniZinc::OverflowHandler::install();
#else
    struct sigaction old_segv;
    stack_t old_stack;
    sigaction(SIGSEGV, nullptr, &old_segv);
    sigaltstack(nullptr, &old_stack);
    const char* argv[] = {""};
    MiniZinc::OverflowHandler::install(argv);
    sigaction(SIGSEGV, &old_segv, nullptr);
    sigaltstack(&old_stack, nullptr);
#endif
}

// MiniZinc keeps process-wide state (signal handlers in the solver process
// runner, the solver registry), so runs are serialised.
std::mutex run_mutex;

// Stack of the thread each run uses, so the recursion depth a model may reach
// does not depend on the caller's thread (python.exe's main thread: ~1 MiB).
// Address space only: pages are committed as they are touched.
constexpr std::size_t run_stack_size = 64 * 1024 * 1024;

struct StackJob {
    const std::function<void()>* fn;
    std::exception_ptr error;
};

void run_job(StackJob* job) {
    try {
        (*job->fn)();
    } catch (...) {
        job->error = std::current_exception();
    }
}

#ifdef _WIN32
unsigned __stdcall stack_thread(void* p) {
    run_job(static_cast<StackJob*>(p));
    return 0;
}
#else
void* stack_thread(void* p) {
    run_job(static_cast<StackJob*>(p));
    return nullptr;
}
#endif

// Runs fn on a new thread with run_stack_size of stack, and waits for it.
void run_with_stack(const std::function<void()>& fn) {
    StackJob job{&fn, nullptr};
#ifdef _WIN32
    auto h = reinterpret_cast<HANDLE>(_beginthreadex(
        nullptr, run_stack_size, stack_thread, &job, STACK_SIZE_PARAM_IS_A_RESERVATION, nullptr));
    if (h == nullptr) {
        throw std::runtime_error("cannot start MiniZinc run thread");
    }
    WaitForSingleObject(h, INFINITE);
    CloseHandle(h);
#else
    pthread_attr_t attr;
    pthread_attr_init(&attr);
    pthread_attr_setstacksize(&attr, run_stack_size);
    pthread_t t;
    int rc = pthread_create(&t, &attr, stack_thread, &job);
    pthread_attr_destroy(&attr);
    if (rc != 0) {
        throw std::runtime_error("cannot start MiniZinc run thread");
    }
    pthread_join(t, nullptr);
#endif
    if (job.error) {
        std::rethrow_exception(job.error);
    }
}

// Mirrors run() in libminizinc's minizinc.cpp, minus signal re-raising and
// process exit. `signal` receives the signal that stopped the run, or 0.
int run_solver(const std::vector<std::string>& args, const std::string& model,
               std::ostream& os, std::ostream& log, CancelToken* cancel, int& signal) {
    using namespace MiniZinc;
    bool json_stream = std::find(args.begin(), args.end(), "--json-stream") != args.end();
    try {
        Timer start_time;
        bool success = false;
        MznSolver slv(os, log, start_time);
        StackGuard guard;
        Watcher watcher(cancel, slv.flattener());
        try {
            success = slv.run(args, model, "minizinc") != SolverInstance::ERROR;
        } catch (const SignalRaised& e) {
            signal = e.signal();
        } catch (const InternalError& e) {
            log << "MiniZinc has encountered an internal error. This is a bug.\n"
                << "The internal error message was: \n\"" << e.msg() << "\"\n";
        } catch (const Exception& e) {
            if (json_stream || slv.flagEncapsulateJSON) {
                e.json(os);
            } else {
                e.print(log);
            }
        } catch (const std::exception& e) {
            log << e.what() << '\n';
        } catch (...) {
            log << "  UNKNOWN EXCEPTION.\n";
        }
        return success ? 0 : 1;
    } catch (const MiniZinc::Exception& e) {
        std::string what = e.what();
        log << what << (what.empty() ? "" : ": ") << e.msg() << '\n';
        return 1;
    }
}

nb::tuple run(const std::vector<std::string>& args, const std::string& model,
              const std::optional<nb::callable>& on_stdout,
              const std::optional<nb::callable>& on_stderr, CancelToken* cancel) {
    std::string out;
    std::string err;
    std::optional<nb::python_error> callback_error;

    // A sink must not throw: MiniZinc writes from destructors. The first
    // callback error is kept and later output is dropped.
    auto make_sink = [&](const std::optional<nb::callable>& cb,
                         std::string& acc) -> LineBuf::Sink {
        if (!cb) {
            return [&acc](std::string_view s) { acc.append(s); };
        }
        return [&cb, &callback_error](std::string_view s) {
            nb::gil_scoped_acquire gil;
            if (callback_error) {
                return;
            }
            try {
                (*cb)(decode(s));
            } catch (nb::python_error& e) {
                callback_error.emplace(std::move(e));
            }
        };
    };

    int code = 0;
    int signal = 0;
    {
        nb::gil_scoped_release nogil;
        std::lock_guard<std::mutex> lock(run_mutex);
        if (cancel != nullptr && cancel->requested) {
            code = CANCELLED;
        } else {
            run_with_stack([&] {
                LineBuf out_buf(make_sink(on_stdout, out));
                LineBuf err_buf(make_sink(on_stderr, err));
                std::ostream os(&out_buf);
                std::ostream log(&err_buf);
                code = run_solver(args, model, os, log, cancel, signal);
                os.flush();
                log.flush();
                out_buf.finish();
                err_buf.finish();
            });
        }
    }

    if (cancel != nullptr && cancel->requested) {
        code = CANCELLED;
    } else if (signal == SIGINT) {
        PyErr_SetNone(PyExc_KeyboardInterrupt);
        throw nb::python_error();
#ifndef _WIN32
    } else if (signal == SIGTERM) {
        // libminizinc caught a SIGTERM meant for this process: deliver it to
        // the process's own disposition, as the minizinc executable does.
        ::raise(SIGTERM);
#endif
    }
    if (callback_error) {
        throw std::move(*callback_error);
    }
    return nb::make_tuple(code, decode(out), decode(err));
}

}  // namespace

NB_MODULE(_core, m) {
    m.doc() = "In-process MiniZinc driver.";
    init_overflow_handler();

    m.attr("MZN_VERSION") = MZN_VERSION_MAJOR "." MZN_VERSION_MINOR "." MZN_VERSION_PATCH;
    m.attr("CANCELLED") = CANCELLED;

    nb::class_<CancelToken>(m, "CancelToken", "Requests that a running `run` stop.")
        .def(nb::init<>())
        .def(
            "cancel", [](CancelToken& t) { t.requested = true; },
            "Stop the run: compilation stops at its next step and a solver\n"
            "process is terminated (POSIX only).")
        .def_prop_ro("cancelled", [](const CancelToken& t) { return t.requested.load(); });

    m.def(
        "set_stdlib_dir",
        [](const std::string& dir) { MiniZinc::FileUtils::set_share_directory(dir); },
        nb::arg("dir"),
        "Use `dir` as the standard library (and its solvers/) unless\n"
        "MZN_STDLIB_DIR is set. Unlike that variable, it does not reach\n"
        "child processes.");

    m.def("run", &run, nb::arg("args"), nb::arg("model") = "",
          nb::arg("on_stdout") = nb::none(), nb::arg("on_stderr") = nb::none(),
          nb::arg("cancel").none() = nb::none(),
          // The generated stub would otherwise say bare `Callable` and `tuple`.
          nb::sig("def run(args: collections.abc.Sequence[str], model: str = '', "
                  "on_stdout: collections.abc.Callable[[str], object] | None = None, "
                  "on_stderr: collections.abc.Callable[[str], object] | None = None, "
                  "cancel: CancelToken | None = None) -> tuple[int, str, str]"),
          "Run the MiniZinc driver in-process with command-line `args`.\n\n"
          "`model` is model source text, used in place of a model file.\n"
          "Each output line goes to `on_stdout` / `on_stderr` if given;\n"
          "otherwise it is collected.\n\n"
          "Returns (exit_code, stdout, stderr). Collected streams are '' when\n"
          "a callback was given. exit_code is CANCELLED if `cancel` stopped\n"
          "the run. Raises KeyboardInterrupt on SIGINT, or the first exception\n"
          "a callback raised.");
}
