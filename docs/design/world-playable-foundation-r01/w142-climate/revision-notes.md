# Execution revision history
- R0 first attempt: init Tguard accidentally referred to undefined st after copy/replacement (NameError, preserved rejected-init.log). Corrected to Ts0-5, the original W141 reference. No annual results from that failed attempt.
- R0 valid-input run: all seven cases executed. The function phase initially validated W and H, but not all signs/finite cases of soil heat capacity B. All executed B values were fixed nonnegative finite values; no behavior change to valid cases.
- R1: add rejection for nonfinite/negative B without changing valid phase equations. Independent phase/replay test includes B NaN and negative, 21 pass. Exact final run is written under final-run and compared to all already retained R0 values.
- Audit first reporting attempt raised json serialization TypeError for numpy.bool_ in W141 regression aggregate, corrected bool conversion. It changed no simulation or threshold. First reporting attempt not counted as a result.
- No earlier frozen numeric/physical acceptance threshold changed.
