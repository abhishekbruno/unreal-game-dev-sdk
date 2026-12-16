# UE 5.8 Solar Elevation & Kelvin Cycle Reference (Original)

Verified engine support: `D:\UE_5.8\Engine\Plugins\Runtime\SunPosition\SunPosition.uplugin` + `ASDKEnvironmentController` (`SDKVisualCore`).

- **Solar Pitch Formula (simplified zenith = 12:00h):**
  - `HourAngleDeg = (TimeHours - 12.0) * 15.0`
  - `SolarPitch = -MaxElevationDeg * cos(HourAngleDeg)` clamped safely when transitioning below horizon so moonlight takes over cleanly (`MoonPitch = -35°`).
- **Kelvin Schedule:**
  - `06:15h` Sunrise: `3400K`, `2.8 lux`
  - `12:00h` High Noon: `5800K`, `10.5 lux`
  - `15:30h` Industrial Overcast Afternoon: `5600K`, `8.0 lux`
  - `18:15h` Golden Hour / Sunset: `3600K`, `3.6 lux`
  - `22:00h` Night Operations: `6800K` moonlight fill (`0.9 lux`), interior high-bay/worklights act as primary pools.
