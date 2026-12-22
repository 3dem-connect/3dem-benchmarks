# Forward Model description

## Read before running forward simulations

- The setup covers typical frequncy/time ranges for exploration scales down to
  1km depth with either controlled-source methods in frequeny- (CSEM) or
  time- (TEM) domain and natural-source audio magnetotellurics (AMT).

- The models can contain either 1 or 2 Rx patches and 1 or 2 Tx (grounded/loop)

- Responses can be computed for a receiver line and/or a receiver grid

- Responses (except AMT) can be computet for a grounded or loop source

- Any single combination of one of the Rx and one of the Tx is possible

- Consider providing results using the suggested
[Data format](#data-format-to-provide-simulation-results)

- This model may serve as basis for further modifications, such as up- or down-
scaling to mimic shallower or deeper exploration scales, or include topography
airborne receivers, or other features...

![Model geometry center](./setup/model_view_center.png)
*3D view of central model area, anomalies (plate: blue, cylinder: red) and
transmitters (dipole: green, loop: orange).*

![Model geometry xy-plane](./setup/model_view_xy_plane.png)
*XY_horizontal slice at surface of model; Tx (dipole: green, loop: orange),
Rx (blue dots), and the two anomalies are indicated.

![Model geometry xz-plane](./setup/model_view_xz_plane.png)
*XZ-vertical slice through the model with layers, anomalies (greyish colors),
and receivers at the surface (blue dots); resistivity values are indicated.*

## Model setup

- **2 layer model**:
    - 1st layer thickness:<br>
        300m
    - resistivities:<br>
        500Ohmm, 5000Ohmm

- **2 possible Tx**:
    - [Grounded Tx](./setup/tx_grounded.dat):<br>
        1km from y=-500 to y=500m, x=0, z=0,
    - [Loop Tx](./setup/tx_loop.dat):<br>
        1km * 1km: x/y from (-500, -500) - (500, 500) m

- **2 possible Rx**:
    - [Central Rx profile](./setup/rx_line.dat):<br>
        3km from x=-1500 to x=1500, y=0, z=0
    - [Receiver grid](./setup/rx_grid.dat):<br>
        3km * 800m with 50m inline x 100m point spacing
        x/y from (-1500., -400) to (1500, 400) m

- **Anomaly description**
    - eastern anomaly: thin plate, tilted
        - plate thickness:<br>
            50m
        - plate dimensions:<br>
            300m (length, x-dim before rot.) * 500m (width, y-dim before rot.)
        - plate original (central rotation point):<br>
            (-500, 0, -150)
        - declination:<br>
            45°
        - inclination:<br>
            45°
        - resistivity:<br>
            10 Ohmm

    - western anomaly: cylinder
        - size:<br>
            100m radius * 500m length (in x-direction)
        - center:<br>
            (400, 100, -150)
        - resistivity:<br>
            5000 Ohmm

- **CSEM setup**
    - frequencies:<br>
        [1, 10, 100, 1000, 10000] (Hz)

- **AMT setup**
    - frequencies:<br>
        [1, 10, 100, 1000, 10000] (Hz)
    - no CSEM TX but MT-like sources (Two polarizations as boundary-condition)

- **TEM setup**
    - times range:<br>
        [0.0001 - 1] (s), 41 log-steps with 10 per decade between 0.1ms and 1s

    - Notice: This time range was chosen with the primary purpose to match the
        related frequency-ranges in the AMT or CSEM setups. The visible signal
        of the anomalies is in the time window from 0.1ms - 10ms,
        later times can be of interest to benchmark low signal responses and
        boundary-effects on the transient data.

## Data format to provide simulation results

- Please provide seperate files for each Rx patch or combination of Rx and Tx
- Individual tags may include software used, date, modeler name
- Store either under *amt_results", "csem_results", "tem_results" directories
- Use the name of simulation code as "DIR_NAME"
- Use data file names with an "INDIVIDUAL_TAG", e.g., "RR_21_11_2026_Et_p1_"

- **AMT setup**
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx01.dat
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx02.dat

- **CSEM/TEM setup**
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx01_Tx01.dat
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx01_Tx02.dat
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx02_Tx01.dat
    - *DIR_NAME/INDIVIDUAL_TAG_*Rx02_Tx02.dat

- **File format**
    - Preferably, use suggested file format for uploading responses:
    **[AMT](./amt_results/custemx/17_12_2026_MT_p1_direct_Rx01.dat)**,
    **[CSEM](./csem_results/custemx/17_12_2026_Et_p2_direct_Rx01_Tx01.dat)**,
    **[TEM](./tem_results/custemx/22_12_2026_IE_p1_direct_Rx01_Tx01.dat)**,
    - Writer and reader helper functions in Python, which may be easily adapted
    (with AI support) to work with other codes and programming languages are
    available **[HERE](./utils)**
    - Alternatively, consider established data formats (e.g., EDI or EMData)
    that are self-descriptive, well-documented, and readily parseable.

## Model setup in custemx

- **[See here](./run/custemx/custemx_README.md)**

## Results computed with custemx

- **Note: Selected responses for visualization purposes, no final results**
- Type and style of plots, calculating different statistics, will develop

![AMT repsonses](./amt_results/custemx/ZT_resp_p1p2_profile.png)
*AMT repsonses.*
![AMT misfits](./amt_results/custemx/ZT_misf_p1p2_profile.png)
*AMT misfits.*

![CSEM repsonses](./csem_results/custemx/EH_resp_EtEs_p2_profile.png)
*CSEM repsonses.*
![CSEM misfits](./csem_results/custemx/EH_misf_EtEs_p2_profile.png)
*CSEM misfits.*

![TEM repsonses](./tem_results/custemx/EdB_resp_IEvsRA_p2_profile.png)
*TEM repsonses.*

