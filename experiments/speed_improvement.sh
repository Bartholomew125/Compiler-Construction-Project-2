#!/bin/bash

ITERATIONS=100

# Measuring time in bash: https://unix.stackexchange.com/questions/744650/measuring-execution-time-of-bash-and-custom-shell
start_before=$(date +%s%N)

# Looping over files in bash: https://stackoverflow.com/questions/8512462/looping-through-all-files-in-a-directory
for prog in experiments/compiled_programs/before_fto/*; do
    echo "$prog"
    for ((i=1;i<=ITERATIONS;i++)); do
        "$prog" < experiments/inputs.txt > /dev/null
    done
done

end_before=$(date +%s%N)
time_before=$((end_before-start_before))


start_after=$(date +%s%N)

for prog in experiments/compiled_programs/after_fto/*; do
    echo "$prog"
    # https://stackoverflow.com/questions/169511/how-do-i-iterate-over-a-range-of-numbers-defined-by-variables-in-bash
    for ((i=1;i<=ITERATIONS;i++)); do
        "$prog" < experiments/inputs.txt > /dev/null
    done
done

end_after=$(date +%s%N)
time_after=$((end_after-start_after))


difference=$((time_before-time_after))

# Convert nano to milli sec
echo "Before FTO: $((time_before/1000000)) ms"
echo "After FTO: $((time_after/1000000)) ms"
echo "Difference: $((difference/1000000)) ms"
