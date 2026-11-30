# Fast-path benchmark, 3 repeats

A check passes only when all repeats pass it; `fail (k/N)` gives the passing repeats. A repeat that never reached a problem counts as not passing.

| problem | handoff | asked | confirmed | force | direction | material | safety_factor | objective | limits | vary | family | no_silent_default | feasible | pick_gap | dense_gap | sim_gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| t01_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t02_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t03_clean_mass | **fail** (2/3) | pass | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | **fail** (2/3) | info | info |
| t04_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t05_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t06_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t07_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t08_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t09_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t10_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |

**127 / 140 combined checks pass** (n/a and info not counted).

## Pick (gap to the fast path's own best, per repeat)

| problem | r1 | r2 | r3 |
| --- | --- | --- | --- |
| t01_clean_mass | +0.0% | +0.0% | +0.0% |
| t02_clean_mass | +0.0% | +0.0% | +0.0% |
| t03_clean_mass | +0.0% | +0.0% |  |
| t04_clean_mass | +0.0% | +0.0% | +0.0% |
| t05_clean_mass | +0.0% | +0.0% | +0.0% |
| t06_clean_mass | +0.0% | +0.0% | +0.0% |
| t07_clean_mass | +0.0% | +0.0% | +0.0% |
| t08_clean_mass | +0.0% | +0.0% | +0.0% |
| t09_clean_mass | +0.0% | +0.0% | +0.0% |
| t10_clean_mass | +0.0% | +0.0% | +0.0% |

## Failures

- r3 t03_clean_mass `handoff`: handed off to ANSYS on a fast-path problem
- r3 t03_clean_mass `confirmed`: confirm_setup was never called
- r3 t03_clean_mass `force`: no optimize result (handoff)
- r3 t03_clean_mass `direction`: no optimize result (handoff)
- r3 t03_clean_mass `material`: no optimize result (handoff)
- r3 t03_clean_mass `safety_factor`: no optimize result (handoff)
- r3 t03_clean_mass `objective`: no optimize result (handoff)
- r3 t03_clean_mass `limits`: no optimize result (handoff)
- r3 t03_clean_mass `vary`: no optimize result (handoff)
- r3 t03_clean_mass `family`: no optimize result (handoff)
- r3 t03_clean_mass `no_silent_default`: no optimize result (handoff)
- r3 t03_clean_mass `feasible`: no optimize result (handoff)
- r3 t03_clean_mass `pick_gap`: no optimize result (handoff)
