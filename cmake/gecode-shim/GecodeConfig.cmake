# Satisfies libminizinc's find_package(Gecode CONFIG) with the Gecode built in
# this tree (FetchContent in the top-level CMakeLists.txt). The Gecode::gecode*
# targets it links are aliases that Gecode's own CMake defines.
set(Gecode_FOUND TRUE)
set(Gecode_VERSION ${MZN_GECODE_VERSION})
set(Gecode_INCLUDE_DIRS ${gecode_SOURCE_DIR} ${gecode_BINARY_DIR})
