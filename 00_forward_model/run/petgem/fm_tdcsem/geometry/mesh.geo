// 3D-EM forward benchmark mesh with the grounded wire and the loop embedded
// in z = 0. Geometry and size parameters: ../../shared/geometry/benchmark.geo.
If (!Exists(TX))   TX   = 1;       EndIf
If (!Exists(L))    L    = 200e3;   EndIf
If (!Exists(ZTOP)) ZTOP = 200e3;   EndIf
If (!Exists(ZBOT)) ZBOT = -200e3;  EndIf
Include "../../shared/geometry/benchmark.geo";
