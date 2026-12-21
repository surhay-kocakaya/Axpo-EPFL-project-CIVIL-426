# Hydropower turbine efficiency: estimation and change diagnosis

Course project of CIVIL-426 *Machine Learning for Predictive Maintenance Applications* at EPFL (autumn 2026), built on the Axpo data challenge. Our group won first place, judged by Axpo's engineers.

A turbine loses efficiency as it wears, but no sensor measures efficiency directly. The challenge asked for two things:

1. **Task 1:** estimate the daily relative efficiency of the units of a test stage from their operating signals (power, flow, pressures, guide vane opening, water temperature and others), with a model trained on other stages that have a reference value from Axpo.
2. **Task 2:** explain every change of that estimate: a physical change of the machine (wear, a revision) or an artefact (a drifting sensor, an offset, a changed way of operating the plant).

## About the data

The challenge data are confidential and belong to Axpo, and the licence allows sharing code only with synthetic or public data. This repository therefore holds the code only:

- no data files and no files built from the data;
- no notebook outputs: no tables, figures or printed values;
- none of the notes in which we read our results, and a few plant-specific constants (sensor limits, synchronous speeds) set to `None`.

The notebooks are otherwise the code we ran. To run them, the course's data release is needed (see *Running the notebooks*).

## Approach

```mermaid
flowchart LR
    A["Raw 30 s signals"] --> B["Cleaning: logger freezes, physical ranges, stuck sensors, energy balance"]
    B --> C["5 min tables, no gap hidden"]
    C --> D["Efficiency from the signals: P / (ρ g Q H)"]
    D --> E["Own normal model per unit, fitted on its first year"]
    E --> F["Own residual: efficiency minus normal"]
    F --> G["Ridge on PCA, units held out in turn"]
    G --> H["Daily relative efficiency"]
    H --> I["Task 2: change points, twin test, root cause, wear, virtual sensors"]
```

**A physical prior with a data-driven correction.** Each unit's efficiency is computed from its own signals: electrical power divided by the hydraulic power of its water, ρ g Q H, with the head taken at the turbine inlet. This value carries a constant offset that differs from unit to unit, because the sensors are mounted and calibrated differently, so a unit is only ever compared with itself. A 1 % error in power, flow or head moves it by about 0.9 pp, the size of the changes we look for, which is why every change also needs a sensor check.

**Each unit against its own first year.** A linear *own normal model*, fitted on the unit's first year, predicts its efficiency from the operating point: the opening, its square, the water temperature and the inlet pressure. The *own residual* (measured minus expected) therefore ignores changes of load, season and head, and moves when the machine or one of its sensors changes. A Ridge regression on standardised, PCA-compressed inputs maps the own residual and six physics-motivated features (generator losses, the corrective terms of the thermodynamic reference method, the twin unit on the shared waterway, unsteady running, the turbine type) to Axpo's relative efficiency.

**Validation that imitates the test.** The test stage is a machine the model never sees, so validation holds out whole units, never random days: the target changes slowly, and neighbouring days are strongly correlated. Scalers, penalties and models are fitted inside the training units only, and nothing is fitted on the test stage apart from each unit's own normal model, which needs no label. Every choice made with a held-out unit in view is stated and kept only if a day-by-day paired comparison with a block bootstrap shows a real difference.

**Explaining the estimate (Task 2).**

- *Change points:* a change score (median of the next 30 running days minus the previous 30) and a persistence rule, with the threshold calibrated on days where the reference itself does not change, on a stage with a known truth.
- *Twin test:* at the same opening, a unit's efficiency must not count the other unit's running as a loss of the machine; the head loss in the shared waterway explains what the first version of the model got wrong.
- *Root cause:* the model is linear, so each step of the estimate splits exactly into input contributions, and the own residual splits into a power, a flow and a pressure part (log P − log Q − log p).
- *Physical or artefact:* each change is tested against what wear (only downward, persistent) and a revision (one step up during a stop) must look like, with the twin unit as a natural control.
- *Wear:* slopes per year on comparable weeks, with the season and the listed events fitted out and 95 % intervals from resampling whole months.
- *Virtual sensors:* the head lost between the surge tank and the turbine grows with the square of the real flow, which gives a second flow measurement that does not depend on the flow meter; the same physics checks the pressure sensors against the upper water level.
- *A stage without any reference:* the estimate is judged by physics and by measurements it does not use (the other units and the pump mode).

## Repository

| Notebook | What it does | Authors |
|---|---|---|
| `data_analysis/Task_EDA.ipynb` | Exploratory analysis of all eight stages, the physics-based efficiency, the design decisions | Surhay Kocakaya |
| `data_preprocessing/Preprocessing_last_version.ipynb` | Cleaning, 5 min resampling, operating-condition labels, features, the final unit tables | team notebook |
| `model/model_experiment/Task1_models_experiment.ipynb` | Task 1 model development step by step: baselines, Ridge, Lasso, boosting, the surrogate and the own residual | Surhay Kocakaya |
| `model/final_model/model_tuned.ipynb` | The final model: test-stage predictions, the runner revision step, the application to a stage without a reference | team notebook |
| `explaining_results/task_2.ipynb` | Task 2: change points, twin test, root causes, wear, virtual sensors | Surhay Kocakaya |

`check_public.py` checks the repository for data files, outputs and dates of the data. Run it before every push: `python check_public.py`.

The notebooks refer to a tuning notebook (`model_tuning.ipynb`) and to other model notebooks of our group that are not part of this repository.

## Team

Group G: Surhay Kocakaya, Nathan Kabas Kuroiwa, Fannata Sédiko and Youssef Ziti. The two team notebooks above were written together; Nathan Kabas Kuroiwa tuned the final model, and Youssef Ziti built the operating-condition labels.

## Running the notebooks

With access to the course release, put `data.zip` in the repository root (it stays out of git, like everything built from it) and run, each with Restart and Run All:

1. `data_preprocessing/Preprocessing_last_version.ipynb`, which writes the unit tables to `processed_data/`;
2. `model/final_model/model_tuned.ipynb`;
3. `explaining_results/task_2.ipynb`.

The EDA and the Task 1 experiments run on their own (the Task 1 notebook after step 1). The withheld constants have to be set first.

Python 3.12 with the packages in `requirements.txt` (the course environment).

Running a notebook saves its outputs into the file. Clear all outputs before committing, and run `python check_public.py` before pushing.
