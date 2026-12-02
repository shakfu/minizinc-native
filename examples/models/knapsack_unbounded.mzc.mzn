% Solution checker for knapsack_unbounded.mzn. Written for pyminizinc's
% examples; not part of the MiniZinc Handbook collection.
int: n;
set of int: OBJ = 1..n;
int: capacity;
array[OBJ] of int: profit;
array[OBJ] of int: size;

array[OBJ] of int: x; % the solution being checked

output [
  if exists(i in OBJ)(x[i] < 0) then "INCORRECT: negative amount\n"
  elseif sum(i in OBJ)(size[i] * x[i]) > capacity then "INCORRECT: over capacity\n"
  else "CORRECT: uses \(sum(i in OBJ)(size[i] * x[i])) of \(capacity)\n"
  endif
];
