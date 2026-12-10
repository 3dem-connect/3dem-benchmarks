// ============================================================================
// 3D-EM forward benchmark: 2-layer earth (500 / 5000 ohm-m, interface at
// z = -300 m), tilted plate (10 ohm-m) and cylinder (5000 ohm-m) in layer 1,
// air above z = 0 (z up). gmsh built-in kernel.
//
// Physical volumes (sigma table row = tag - 1):
//   1 air, 2 layer 1, 3 basement, 4 plate, 5 cylinder
//
// Parameters (set before the Include or with -setnumber):
//   TX        1: grounded wire and loop embedded in z = 0 (CSEM, TEM); 0: none (MT)
//   L         half width of the domain in x and y (m)
//   ZTOP      top of the air (m)
//   ZBOT      bottom of the domain (m)
//   H_RX      element size at the receivers (m)
//   H_WIRE    wire segment length = dipole length (m), edges of the wires
//   H_PLATE   element size on the plate (m)
//   H_CYL     element size on the cylinder (m)
//   H_MID     element size 400 m away from the survey (m)
//   H_5KM     element size 5 km away from the survey (m)
//   H_FAR     element size at the boundaries (m)
//
// Survey and anomaly coordinates: survey_data.geo (shared/scripts/make_survey.py).
// ============================================================================

If (!Exists(TX))      TX      = 1;       EndIf
If (!Exists(L))       L       = 200e3;   EndIf
If (!Exists(ZTOP))    ZTOP    = 200e3;   EndIf
If (!Exists(ZBOT))    ZBOT    = -200e3;  EndIf
If (!Exists(H_RX))    H_RX    = 20;      EndIf
If (!Exists(H_WIRE))  H_WIRE  = 10;      EndIf
If (!Exists(H_PLATE)) H_PLATE = 15;      EndIf
If (!Exists(H_CYL))   H_CYL   = 20;      EndIf
If (!Exists(H_MID))   H_MID   = 80;      EndIf
If (!Exists(H_5KM))   H_5KM   = 600;     EndIf
If (!Exists(H_FAR))   H_FAR   = 25e3;    EndIf

Include "survey_data.geo";

Z1  = -300;
LCB = H_FAR;

// ---------------------------------------------------------------------------
// Outer box: corner points on the planes ZTOP, 0, Z1, ZBOT (k = 0..3)
// ---------------------------------------------------------------------------
zl[] = {ZTOP, 0, Z1, ZBOT};
For k In {0:3}
  Point(100 + 4*k + 1) = {-L, -L, zl[k], LCB};
  Point(100 + 4*k + 2) = { L, -L, zl[k], LCB};
  Point(100 + 4*k + 3) = { L,  L, zl[k], LCB};
  Point(100 + 4*k + 4) = {-L,  L, zl[k], LCB};
  Line(100 + 4*k + 1) = {100 + 4*k + 1, 100 + 4*k + 2};
  Line(100 + 4*k + 2) = {100 + 4*k + 2, 100 + 4*k + 3};
  Line(100 + 4*k + 3) = {100 + 4*k + 3, 100 + 4*k + 4};
  Line(100 + 4*k + 4) = {100 + 4*k + 4, 100 + 4*k + 1};
  Curve Loop(100 + k) = {100 + 4*k + 1, 100 + 4*k + 2, 100 + 4*k + 3, 100 + 4*k + 4};
  Plane Surface(100 + k) = {100 + k};
EndFor

// Vertical edges and lateral faces of slab k (between planes k and k+1)
For k In {0:2}
  For c In {1:4}
    Line(200 + 4*k + c) = {100 + 4*k + c, 100 + 4*(k+1) + c};
  EndFor
  For c In {1:4}
    cn = c % 4 + 1;
    Curve Loop(200 + 4*k + c) = {100 + 4*k + c, 200 + 4*k + cn, -(100 + 4*(k+1) + c), -(200 + 4*k + c)};
    Plane Surface(200 + 4*k + c) = {200 + 4*k + c};
  EndFor
EndFor

// ---------------------------------------------------------------------------
// Plate: corners 0-3 and 4-7 (faces), six planar faces
// ---------------------------------------------------------------------------
For i In {0:7}
  Point(1000 + i) = {plate_x[i], plate_y[i], plate_z[i], LCB};
EndFor
For i In {0:3}
  Line(1000 + i) = {1000 + i, 1000 + (i + 1) % 4};
  Line(1004 + i) = {1004 + i, 1004 + (i + 1) % 4};
  Line(1008 + i) = {1000 + i, 1004 + i};
EndFor
Curve Loop(1000) = {1000, 1001, 1002, 1003};
Plane Surface(1000) = {1000};
Curve Loop(1001) = {1004, 1005, 1006, 1007};
Plane Surface(1001) = {1001};
For i In {0:3}
  Curve Loop(1002 + i) = {1000 + i, 1008 + (i + 1) % 4, -(1004 + i), -(1008 + i)};
  Plane Surface(1002 + i) = {1002 + i};
EndFor
Surface Loop(1000) = {1000:1005};
Volume(4) = {1000};

// ---------------------------------------------------------------------------
// Cylinder: 32-sided prism, caps 0-31 (x0) and 32-63 (x1)
// ---------------------------------------------------------------------------
NC = 32;
For i In {0:2*NC-1}
  Point(2000 + i) = {cyl_x[i], cyl_y[i], cyl_z[i], LCB};
EndFor
For i In {0:NC-1}
  Line(2000 + i)      = {2000 + i, 2000 + (i + 1) % NC};
  Line(2000 + NC + i) = {2000 + NC + i, 2000 + NC + (i + 1) % NC};
  Line(2000 + 2*NC + i) = {2000 + i, 2000 + NC + i};
EndFor
Curve Loop(2000) = {2000:2000 + NC - 1};
Plane Surface(2000) = {2000};
Curve Loop(2001) = {2000 + NC:2000 + 2*NC - 1};
Plane Surface(2001) = {2001};
For i In {0:NC-1}
  Curve Loop(2002 + i) = {2000 + i, 2000 + 2*NC + (i + 1) % NC, -(2000 + NC + i), -(2000 + 2*NC + i)};
  Plane Surface(2002 + i) = {2002 + i};
EndFor
Surface Loop(2000) = {2000:2001 + NC};
Volume(5) = {2000};

// ---------------------------------------------------------------------------
// Earth and air volumes
// ---------------------------------------------------------------------------
Surface Loop(1) = {100, 101, 201:204};
Volume(1) = {1};
Surface Loop(2) = {101, 102, 205:208};
Volume(2) = {2, 1000, 2000};
Surface Loop(3) = {102, 103, 209:212};
Volume(3) = {3};

// ---------------------------------------------------------------------------
// Transmitters on z = 0: grounded wire x = tx1[0], y = tx1[1] .. tx1[2];
// loop [tx2[0], tx2[2]] x [tx2[1], tx2[3]], split where the wire meets it.
// Nodes every H_WIRE m, so every dipole sits at an edge midpoint.
// ---------------------------------------------------------------------------
If (TX)
  xw = tx1[0];
  Point(3001) = {tx2[0], tx2[1], 0, H_WIRE};
  Point(3002) = {xw,     tx2[1], 0, H_WIRE};
  Point(3003) = {tx2[2], tx2[1], 0, H_WIRE};
  Point(3004) = {tx2[2], tx2[3], 0, H_WIRE};
  Point(3005) = {xw,     tx2[3], 0, H_WIRE};
  Point(3006) = {tx2[0], tx2[3], 0, H_WIRE};
  Line(3001) = {3001, 3002};
  Line(3002) = {3002, 3003};
  Line(3003) = {3003, 3004};
  Line(3004) = {3004, 3005};
  Line(3005) = {3005, 3006};
  Line(3006) = {3006, 3001};
  Line(3007) = {3002, 3005};
  Transfinite Curve{3001} = Round((xw - tx2[0]) / H_WIRE) + 1;
  Transfinite Curve{3002} = Round((tx2[2] - xw) / H_WIRE) + 1;
  Transfinite Curve{3003} = Round((tx2[3] - tx2[1]) / H_WIRE) + 1;
  Transfinite Curve{3004} = Round((tx2[2] - xw) / H_WIRE) + 1;
  Transfinite Curve{3005} = Round((xw - tx2[0]) / H_WIRE) + 1;
  Transfinite Curve{3006} = Round((tx2[3] - tx2[1]) / H_WIRE) + 1;
  Transfinite Curve{3007} = Round((tx1[2] - tx1[1]) / H_WIRE) + 1;
  Curve{3001:3007} In Surface{101};
EndIf

// Receivers on z = 0 (evaluated 0.1 m below)
NRX = #rx_x[];
For i In {0:NRX-1}
  Point(10000 + i) = {rx_x[i], rx_y[i], 0, H_RX};
EndFor
Point{10000:10000 + NRX - 1} In Surface{101};

// ---------------------------------------------------------------------------
// Element size
// ---------------------------------------------------------------------------
Field[1] = Distance;
Field[1].PointsList = {10000:10000 + NRX - 1};

Field[2] = Threshold;
Field[2].InField = 1;
Field[2].SizeMin = H_RX;
Field[2].SizeMax = H_MID;
Field[2].DistMin = 15;
Field[2].DistMax = 400;
Field[2].StopAtDistMax = 1;

Field[3] = Threshold;
Field[3].InField = 1;
Field[3].SizeMin = H_MID;
Field[3].SizeMax = H_5KM;
Field[3].DistMin = 400;
Field[3].DistMax = 5000;
Field[3].StopAtDistMax = 1;

Field[4] = Threshold;
Field[4].InField = 1;
Field[4].SizeMin = H_5KM;
Field[4].SizeMax = H_FAR;
Field[4].DistMin = 5000;
Field[4].DistMax = L;

Field[5] = Distance;
Field[5].SurfacesList = {1000:1005};
Field[5].Sampling = 60;
Field[6] = Threshold;
Field[6].InField = 5;
Field[6].SizeMin = H_PLATE;
Field[6].SizeMax = H_FAR;
Field[6].DistMin = 10;
Field[6].DistMax = 10 + (H_FAR - H_PLATE) * 3;

Field[7] = Distance;
Field[7].SurfacesList = {2000:2001 + NC};
Field[7].Sampling = 40;
Field[8] = Threshold;
Field[8].InField = 7;
Field[8].SizeMin = H_CYL;
Field[8].SizeMax = H_FAR;
Field[8].DistMin = 10;
Field[8].DistMax = 10 + (H_FAR - H_CYL) * 3;

fe[] = {2, 3, 6, 8};
If (TX)
  Field[9] = Distance;
  Field[9].CurvesList = {3001:3007};
  Field[9].Sampling = 600;
  Field[10] = Threshold;
  Field[10].InField = 9;
  Field[10].SizeMin = H_WIRE;
  Field[10].SizeMax = H_FAR;
  Field[10].DistMin = 10;
  Field[10].DistMax = 10 + (H_FAR - H_WIRE) * 3;
  fe[] += {10};
EndIf

// Earth: the fields above, restricted to the earth volumes and z = 0
Field[11] = Min;
Field[11].FieldsList = {fe[]};
Field[12] = Restrict;
Field[12].InField = 11;
Field[12].VolumesList = {2, 3, 4, 5};
Field[12].SurfacesList = {101, 102, 1000:1005, 2000:2001 + NC};
Field[12].PointsList = {10000:10000 + NRX - 1};
If (TX)
  Field[12].CurvesList = {3001:3007};
EndIf

// Air: grading 0.5 from the receivers and the wires
Field[13] = Threshold;
Field[13].InField = 1;
Field[13].SizeMin = H_RX;
Field[13].SizeMax = H_5KM;
Field[13].DistMin = 15;
Field[13].DistMax = 15 + 2 * (H_5KM - H_RX);
Field[13].StopAtDistMax = 1;
fa[] = {13};
If (TX)
  Field[14] = Threshold;
  Field[14].InField = 9;
  Field[14].SizeMin = H_WIRE;
  Field[14].SizeMax = H_5KM;
  Field[14].DistMin = 10;
  Field[14].DistMax = 10 + 2 * (H_5KM - H_WIRE);
  Field[14].StopAtDistMax = 1;
  fa[] += {14};
EndIf
Field[15] = Min;
Field[15].FieldsList = {fa[]};
Field[16] = Restrict;
Field[16].InField = 15;
Field[16].VolumesList = {1};

Field[20] = Min;
Field[20].FieldsList = {4, 12, 16};
Background Field = 20;

Mesh.MeshSizeExtendFromBoundary = 0;
Mesh.MeshSizeFromPoints = 0;
Mesh.MeshSizeFromCurvature = 0;
Mesh.Optimize = 1;
Mesh.MshFileVersion = 2.2;

Physical Volume("air", 1)      = {1};
Physical Volume("layer1", 2)   = {2};
Physical Volume("basement", 3) = {3};
Physical Volume("plate", 4)    = {4};
Physical Volume("cylinder", 5) = {5};
