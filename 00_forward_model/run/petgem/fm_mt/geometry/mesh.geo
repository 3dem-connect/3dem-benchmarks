// 3D-EM forward benchmark mesh for MT: no transmitters, bottom 7 skin depths
// of the basement at 1 Hz. Geometry and size parameters:
// ../../shared/geometry/benchmark.geo.
If (!Exists(TX))   TX   = 0;       EndIf
If (!Exists(L))    L    = 200e3;   EndIf
If (!Exists(ZTOP)) ZTOP = 200e3;   EndIf
If (!Exists(ZBOT)) ZBOT = -250e3;  EndIf
Include "../../shared/geometry/benchmark.geo";
