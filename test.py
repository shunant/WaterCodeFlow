from line_filter import LineFilter
from non_instruction_lines import definitely_not_changes, parse_code
import timeit

old_time = timeit.timeit(lambda: definitely_not_changes(parse_code()), number=1000)
new_time = timeit.timeit(lambda: LineFilter("sample.py").lines_no_changes(), number=1000)

print(f"old: {old_time:.4f}s total, new: {new_time:.4f}s total")