directory = ARGC ? ARG1 : "results/experiments"
small = directory . "/small-optimal.csv"
controls = directory . "/controls.csv"
scenarios = directory . "/scenarios.csv"

set datafile separator comma
set datafile columnheaders
set style fill solid 0.9 noborder
set grid ytics back linecolor rgb "#dce2e7"
set border 3 linecolor rgb "#4b5563"
set tics nomirror
set key outside top right horizontal
set boxwidth 0.21 absolute

set terminal svg size 940,445 font "sans,12" background rgb "#ffffff"
set output directory . "/small-optimal.svg"
set title "Distance to the offline optimum on small workloads\n0% = exact optimum, shown by a zero-height bar"
set ylabel "Weighted flow above optimum (%)\nLower is better"
set xrange [0.5:7.5]
set yrange [0:*]
set xtics ("Future-heavy" 1, "FIFO-optimal" 2, "Memory fit" 3, "Seed 1701" 4, "Seed 1702" 5, "Seed 1703" 6, "Seed 1704" 7)
plot small using (strcol("method") eq "fifo" ? column("case_index") - 0.23 : 1/0):"optimal_gap_wft_percent" with boxes lc rgb "#64748b" title "FIFO", \
     small using (strcol("method") eq "local-queue" ? column("case_index") : 1/0):"optimal_gap_wft_percent" with boxes lc rgb "#2563eb" title "Local / queue", \
     small using (strcol("method") eq "local-weighted-wait" ? column("case_index") + 0.23 : 1/0):"optimal_gap_wft_percent" with boxes lc rgb "#15795e" title "Local / weighted wait"
unset output
if (ARGC > 1 && ARG2 eq "small") exit

method_x(method) = method eq "fifo" ? 1 : (method eq "queue-2000" ? 2 : (method eq "queue-10000" ? 3 : 4))
set terminal svg size 1180,490 font "sans,12" background rgb "#ffffff"
set output directory . "/controls.svg"
set multiplot layout 1,2 title "Budget and candidate order on the course workloads"
set title "Weighted flow reduction relative to FIFO\n0% = same weighted flow as FIFO"
set ylabel "Weighted flow reduction (%)\nHigher is better"
set xrange [0.5:4.5]
set yrange [*:*]
set xtics ("FIFO" 1, "Queue 2k" 2, "Queue 10k" 3, "Weighted wait 2k" 4)
set xzeroaxis lc rgb "#4b5563"
plot controls using (strcol("dataset") eq "tasks1" ? method_x(strcol("method")) - 0.12 : 1/0):"wft_improvement_percent" with boxes lc rgb "#2563eb" title "tasks1", \
     controls using (strcol("dataset") eq "tasks2" ? method_x(strcol("method")) + 0.12 : 1/0):"wft_improvement_percent" with boxes lc rgb "#15795e" title "tasks2"
unset xzeroaxis
set title "Scheduling runtime (log scale)\nOne measured run per point"
set ylabel "Elapsed time (seconds)\nLower is better"
set logscale y
plot controls using (strcol("dataset") eq "tasks1" ? method_x(strcol("method")) - 0.12 : 1/0):"elapsed_seconds" with points pt 7 ps 1.4 lc rgb "#2563eb" title "tasks1", \
     controls using (strcol("dataset") eq "tasks2" ? method_x(strcol("method")) + 0.12 : 1/0):"elapsed_seconds" with points pt 5 ps 1.4 lc rgb "#15795e" title "tasks2"
unset logscale y
unset multiplot
unset output

set terminal svg size 1240,485 font "sans,12" background rgb "#ffffff"
set output directory . "/scenarios.svg"
set title "Weighted flow reduction relative to FIFO across scenarios\n0% = FIFO baseline; below 0% means higher weighted flow than FIFO"
set ylabel "Weighted flow reduction (%)\nHigher is better"
set xrange [0.5:9.5]
set yrange [*:*]
set xzeroaxis lc rgb "#4b5563"
set xtics ("T1 reference" 1, "T1 compressed" 2, "T1 equal speed" 3, "T1 wide memory" 4, "T2 reference" 5, "T2 compressed" 6, "T2 equal speed" 7, "T2 wide memory" 8, "Synthetic bursts" 9)
plot scenarios using (strcol("method") eq "spt" ? column("case_index") - 0.23 : 1/0):"wft_improvement_percent" with boxes lc rgb "#64748b" title "SPT", \
     scenarios using (strcol("method") eq "edf" ? column("case_index") : 1/0):"wft_improvement_percent" with boxes lc rgb "#b25b24" title "EDF", \
     scenarios using (strcol("method") eq "local-search" ? column("case_index") + 0.23 : 1/0):"wft_improvement_percent" with boxes lc rgb "#15795e" title "Local / weighted wait 2k"
unset output
