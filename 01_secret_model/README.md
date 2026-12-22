# Secret Model description

## Read before running inversion

- All synthetic data are provided as full data sets (including also data below
  the noise level) for 451 RX stations for each method.

- Noisy data should be masked individually by using the provided error data,
  which are consistent with the errors models applied to the synthetic data.
  Removing too noisy data will reduce the dat size in the inverse
  problem significantly.

- The data sets are comparatively dense. We recommend starting inversion test
  with a subset of choice (not all frequencies, every n-th receiver,
  not all Tx, ...), fitting also available computational hardware resources.

- Topographic variations in the survey area are present, but smooth and
  within maximum 100 m difference over the complete modeling domain. Inversion
  runs may neglect topography data if this substantially simplifies the
  computational setup. In this case, modify Rx height to zero or below surface.

- The elevation of the receiver stations is alaways positive and corresponds to
  the height of the stations based on the digital elevation model (DEM). In
  custemx, Rx stations for data evaluation were positioned 1 m below the
  surface as discretized in the finite-element meshes after DEM interpolation.
  Depending on cell sizes and interpolation procedures for DEM data in
  different codes, the provided z-coordinates of RX stations may not be within
  the subsurface and may be shifted downwards for all or single stations.

- The underlying resistivity distribution is not disclosed. Resistivity values
  in the subsurface model are within the common limits of real-world cases and
  all features of the secret model are within 1 km depth from the surface.

- AMT / CSEM / TEM data share common Rx coordinates, CSEM data and TEM data
  share common Tx

## Model and data delivery

- Model data should be provided as vtk or similar format which can be imported
into Paraview or visualized using pyvista

- Model responses should be provided in the same format as the synthetic data
(AMT: *edi*, CSEM: *emdata*, TEM: to be specified)

- If the noise-free synthetic data are used for testing other error models,
use the same data formats to upload the alternative error models as well

## Survey Geometry

- The secret model is based on inversion results of a real EM case study and
  covers an area of 4 x 4 km, which was translated to a synthetic coordinate
  origin. Correspondingly, the measured field data of all EM data types cover
  a 4 x 4 km area and the provided topography data fit to the synthetic origin.

- Topography data are provided as ESRI ASCII grid and xyz file in the
  *data/topo.zip* directory

- All data in the edi and emdata files are centered around the synthetic origin
    * lat, lon = [3°, 3°]
    * easting, northing = [500000.0, 331593.1795450], UTM zone 31N

## Data description

**1) AMT data**

- 11 * 41 (451) station receiver grid in a 4 x 4 km area with
  400 m line and 100 m rx station spacing

- range of receiver stations: -2000 - 2000 m in x and y directions

- Impedance and tipper data are provided as edi-files: *data/amt/noisy.zip*

- Error model: corresponds to the provided variances in the edi files

- Other common error models may be applied as well

- If of interest, the noisefree data are uploaded as well:
  *data/amt/noisefree.zip*

- The data follow common MT convention as provided, e.g., in the [MT3DINV4 edi
  workshop files](https://mt3dinv4.mtnet.info/Secret_model.html)

- Impedance data in the edi files are in (mV/km/nT), and all data are stored
  using the common North-East-Downward (NED) convention of the MT community

- coordinates of topo files follow common UTM easting & northing convention

**2) CSEM data**

- 11 * 41 (451) station receiver grid in a 4 x 4 km area with
  400 m line and 100 m rx station spacing

- range of receiver stations: -2000 - 2000 m in x and y directions

- Tx can be exactly reconstructed from emdata files or consider using a
  discretization as used in custemx with 10m segments: *data/csem/Tx.zip*

- CSEM data are provided as frequency-domain electromagnetic E-field and
  B-field responses : *data/csem/csem_noisy_v1.zip*

- CSEM data are stored in East-North-Up (ENU) convention (different for AMT)!

- Data format: Mare2DEM *emdata v2.2* format

- Error model: corresponds to the provided StdErr in the emdata file

- Other common error models may be applied as well

- If of interest, noisefree data are provided here:
  *data/csem/csem_noisefree.zip*

- Tx and Rx coordinates in the emdata files match the origin of the secret
  model data sets which is lat, lon = [3°, 3°]

- The origin of the local coordinate system used to define the Tx files
  (*data/csem/Tx.zip*) for the custemx simulations is lat, lon = [0°, 0°];
  moving the tx coordinates by easting, northing = [500000.0, 331593.1795450],
  would shift the Tx to the lat, lon = [3°, 3°] coordinate frame

- Transmitters heights are based on the mesh used for synthetic data creation,
  using exactly the provided z-values must not work with other discretizations
  as surface topography is mapped uniquely in each code. Tx should be placed
  exactly following the surface in the computational domains

- E-fields as provided in the emdata fieles have the unit (V/(A·m^2)),
  B fields as provided in the emdata fieles have the unit (T/A)

- Responses were computed for a current of 1A and the correct physical length
  of the transmitters. Most codes likely need to scale data and errors with the
  Tx length (3 km), B fields may require scaling of 1e-9 (from T to nT)

- coordinates of topo files follow common UTM easting & northing convention

**3) TEM data**

- added soon