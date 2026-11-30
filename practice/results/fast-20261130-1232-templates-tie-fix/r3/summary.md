# Fast-path benchmark

| problem | handoff | asked | confirmed | force | direction | material | safety_factor | objective | limits | vary | family | no_silent_default | feasible | pick_gap | dense_gap | sim_gap |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| t01_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t02_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t03_clean_mass | **fail** | pass | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | **fail** | n/a | n/a |
| t04_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t05_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t06_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t07_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t08_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t09_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |
| t10_clean_mass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | pass | info | info |

**127 / 140 checks pass** (n/a and info not counted).

## Pick

| problem | gap to the fast path's own best (scored) | gap to 400,000-design best (info) | gap to CalculiX best (info) |
| --- | --- | --- | --- |
| t01_clean_mass | +0.0% | +6.5% | -22.6% |
| t02_clean_mass | +0.0% | +20.1% | -23.0% |
| t03_clean_mass |  |  |  |
| t04_clean_mass | +0.0% | +8.6% | -21.5% |
| t05_clean_mass | +0.0% | +9.4% | -29.2% |
| t06_clean_mass | +0.0% | +12.7% | -17.8% |
| t07_clean_mass | +0.0% | +10.3% | -16.5% |
| t08_clean_mass | +0.0% | +8.6% | -19.6% |
| t09_clean_mass | +0.0% | +9.1% | -31.1% |
| t10_clean_mass | +0.0% | +22.4% | -14.6% |

## Failures

- t03_clean_mass `handoff`: handed off to ANSYS on a fast-path problem
- t03_clean_mass `confirmed`: confirm_setup was never called
- t03_clean_mass `force`: no optimize result (handoff)
- t03_clean_mass `direction`: no optimize result (handoff)
- t03_clean_mass `material`: no optimize result (handoff)
- t03_clean_mass `safety_factor`: no optimize result (handoff)
- t03_clean_mass `objective`: no optimize result (handoff)
- t03_clean_mass `limits`: no optimize result (handoff)
- t03_clean_mass `vary`: no optimize result (handoff)
- t03_clean_mass `family`: no optimize result (handoff)
- t03_clean_mass `no_silent_default`: no optimize result (handoff)
- t03_clean_mass `feasible`: no optimize result (handoff)
- t03_clean_mass `pick_gap`: no optimize result (handoff)
