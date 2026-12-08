# Changelog

## [0.5.5](https://github.com/haau3/haau3-python/compare/v0.5.4...v0.5.5) (2026-12-08)


### Features

* pharmacy views, a HealthcareService search helper that sends both includes, and outcomes() ([#99](https://github.com/haau3/haau3-python/issues/99)) ([9db286f](https://github.com/haau3/haau3-python/commit/9db286f8315fd6b2cf233cdb37842bc1fc128533))
* the API's spec at 1.0.0-preview.49 ([#101](https://github.com/haau3/haau3-python/issues/101)) ([96769c9](https://github.com/haau3/haau3-python/commit/96769c97568b27f101671e8e6101b8a013b8dd4a))


### Bug Fixes

* the API's spec at 1.0.0-preview.45 ([#98](https://github.com/haau3/haau3-python/issues/98)) ([c651494](https://github.com/haau3/haau3-python/commit/c651494067da648c2db4aa834dd2a488e5a6e837))

## [0.5.4](https://github.com/haau3/haau3-python/compare/v0.5.3...v0.5.4) (2026-11-30)


### Features

* the API's spec at 1.0.0-preview.44 ([#93](https://github.com/haau3/haau3-python/issues/93)) ([eaa7a61](https://github.com/haau3/haau3-python/commit/eaa7a612a3fca2d76f54023bd30d0f9097b72c35))

## [0.5.3](https://github.com/haau3/haau3-python/compare/v0.5.2...v0.5.3) (2026-11-25)


### Features

* search_token() writes a coding as the value a token search takes ([#91](https://github.com/haau3/haau3-python/issues/91)) ([b92c71c](https://github.com/haau3/haau3-python/commit/b92c71c2824a893dc7d9c04eabdfb4d235f466f4))
* the API's spec at 1.0.0-preview.41 ([#90](https://github.com/haau3/haau3-python/issues/90)) ([85cd1e1](https://github.com/haau3/haau3-python/commit/85cd1e197d3a9958ced222734eb3e40080cd46d3))

## [0.5.2](https://github.com/haau3/haau3-python/compare/v0.5.1...v0.5.2) (2026-11-24)


### Features

* escape_search_value() escapes a value a person typed for a FHIR search ([#88](https://github.com/haau3/haau3-python/issues/88)) ([0cc2450](https://github.com/haau3/haau3-python/commit/0cc2450721c941c416731ab5d1dc9be332009af5))

## [0.5.1](https://github.com/haau3/haau3-python/compare/v0.5.0...v0.5.1) (2026-11-24)


### Features

* next_cursor() reads a search page's next cursor ([#86](https://github.com/haau3/haau3-python/issues/86)) ([99142d0](https://github.com/haau3/haau3-python/commit/99142d0d4f07b0ce8c61750d86841c122bb59fe6))

## [0.5.0](https://github.com/haau3/haau3-python/compare/v0.4.5...v0.5.0) (2026-11-24)


### ⚠ BREAKING CHANGES

* Scheduling is searched as FHIR Slot and Schedule, the five Scheduling methods are gone, and errors carry the OperationOutcome alone ([#81](https://github.com/haau3/haau3-python/issues/81))

### Features

* Scheduling is searched as FHIR Slot and Schedule, the five Scheduling methods are gone, and errors carry the OperationOutcome alone ([#81](https://github.com/haau3/haau3-python/issues/81)) ([1cc1fa9](https://github.com/haau3/haau3-python/commit/1cc1fa93b2e41d0d2772e9341f0f8f6f199899f1))
* slot and schedule views, search helpers that send every include, and resolve() and matches() ([#84](https://github.com/haau3/haau3-python/issues/84)) ([a77d48e](https://github.com/haau3/haau3-python/commit/a77d48e9e69a0ff315a42d9b4facbdae96ea24b0))

## [0.4.5](https://github.com/haau3/haau3-python/compare/v0.4.4...v0.4.5) (2026-11-16)


### Bug Fixes

* the API's spec at 1.0.0-preview.36 ([#78](https://github.com/haau3/haau3-python/issues/78)) ([79cbd81](https://github.com/haau3/haau3-python/commit/79cbd810c30622b173ae3d52c06f2e502b6ad660))

## [0.4.4](https://github.com/haau3/haau3-python/compare/v0.4.3...v0.4.4) (2026-11-12)


### Bug Fixes

* the API's spec at 1.0.0-preview.35 ([#76](https://github.com/haau3/haau3-python/issues/76)) ([a96740e](https://github.com/haau3/haau3-python/commit/a96740eefab1be5142dc0b087a7b712a2eafcaf0))

## [0.4.3](https://github.com/haau3/haau3-python/compare/v0.4.2...v0.4.3) (2026-11-12)


### Bug Fixes

* a missing key names the command line and an env file the program did not load, and the first call says when no slot matched ([#74](https://github.com/haau3/haau3-python/issues/74)) ([555d249](https://github.com/haau3/haau3-python/commit/555d2494a573f0d3d2643bb28eb94ba1fd5485ff))

## [0.4.2](https://github.com/haau3/haau3-python/compare/v0.4.1...v0.4.2) (2026-11-12)


### Features

* get() and post() call any operation by its path, with the typed errors ([#71](https://github.com/haau3/haau3-python/issues/71)) ([cfb10bb](https://github.com/haau3/haau3-python/commit/cfb10bb06446dd00c7cb77d25de00868a99400e1))


### Bug Fixes

* the API's spec at 1.0.0-preview.34 ([#72](https://github.com/haau3/haau3-python/issues/72)) ([23d9a94](https://github.com/haau3/haau3-python/commit/23d9a948f21fc4fe981344a92ceea4c747e76035))

## [0.4.1](https://github.com/haau3/haau3-python/compare/v0.4.0...v0.4.1) (2026-11-12)


### Features

* a client that cannot be made says why with a code ([#69](https://github.com/haau3/haau3-python/issues/69)) ([ed0a071](https://github.com/haau3/haau3-python/commit/ed0a071045b52ba509d59ae63e984c49e260bfbf))

## [0.4.0](https://github.com/haau3/haau3-python/compare/v0.3.9...v0.4.0) (2026-11-12)


### ⚠ BREAKING CHANGES

* the key's mode picks the host, and environment calls the Sandbox with no key ([#67](https://github.com/haau3/haau3-python/issues/67))

### Features

* the key's mode picks the host, and environment calls the Sandbox with no key ([#67](https://github.com/haau3/haau3-python/issues/67)) ([e36193c](https://github.com/haau3/haau3-python/commit/e36193c4bdfe1abfcf9ad3f6e060b0a45f665e43))

## [0.3.9](https://github.com/haau3/haau3-python/compare/v0.3.8...v0.3.9) (2026-11-12)


### Features

* app_info adds your app's name and version to the User-Agent ([#64](https://github.com/haau3/haau3-python/issues/64)) ([af81515](https://github.com/haau3/haau3-python/commit/af81515d17bfd0cef0e4a6b205e1ffdf361bf7de))
* the API's spec at 1.0.0-preview.32 ([#66](https://github.com/haau3/haau3-python/issues/66)) ([64b96e7](https://github.com/haau3/haau3-python/commit/64b96e7bbff2865cc110750d97ab9b3dcaf66549))

## [0.3.8](https://github.com/haau3/haau3-python/compare/v0.3.7...v0.3.8) (2026-11-10)


### Features

* lookup_result(), validation_result() and designations() read a terminology answer ([#58](https://github.com/haau3/haau3-python/issues/58)) ([93ece14](https://github.com/haau3/haau3-python/commit/93ece14f44957ebd596197a6d3982503e7681a2e))


### Bug Fixes

* the API's spec at 1.0.0-preview.29 ([#56](https://github.com/haau3/haau3-python/issues/56)) ([e95b4c8](https://github.com/haau3/haau3-python/commit/e95b4c865da455664dbf45d029a9f17869e82d68))

## [0.3.7](https://github.com/haau3/haau3-python/compare/v0.3.6...v0.3.7) (2026-11-04)


### Features

* the API's spec at 1.0.0-preview.25 ([#54](https://github.com/haau3/haau3-python/issues/54)) ([ba8994d](https://github.com/haau3/haau3-python/commit/ba8994da6536ae7cb7ea86cb9fd1217004f4d504))

## [0.3.6](https://github.com/haau3/haau3-python/compare/v0.3.5...v0.3.6) (2026-11-03)


### Bug Fixes

* the API's spec at 1.0.0-preview.24 ([#48](https://github.com/haau3/haau3-python/issues/48)) ([53dc148](https://github.com/haau3/haau3-python/commit/53dc148f22118bdb26dbd5c903ae4936a85464fe))

## [0.3.5](https://github.com/haau3/haau3-python/compare/v0.3.4...v0.3.5) (2026-11-01)


### Bug Fixes

* the API's spec at 1.0.0-preview.21 ([#45](https://github.com/haau3/haau3-python/issues/45)) ([d90e217](https://github.com/haau3/haau3-python/commit/d90e217f58cc33fec59b7398bf4d6db3c56f98ee))

## [0.3.4](https://github.com/haau3/haau3-python/compare/v0.3.3...v0.3.4) (2026-10-31)


### Features

* structure_dosage_request() builds a $structure-dosage request, and the readers are plain functions too ([#42](https://github.com/haau3/haau3-python/issues/42)) ([bf29941](https://github.com/haau3/haau3-python/commit/bf29941c3135900decab62e843c9fada90704c55))

## [0.3.3](https://github.com/haau3/haau3-python/compare/v0.3.2...v0.3.3) (2026-10-31)


### Features

* parameters(), parameter() and review_flags() read a Parameters answer and a Dosage's review flags ([#40](https://github.com/haau3/haau3-python/issues/40)) ([1fdf749](https://github.com/haau3/haau3-python/commit/1fdf74925fcceae011bb8d863cfa543c3d3d5064))
* the API's spec at 1.0.0-preview.20 ([#39](https://github.com/haau3/haau3-python/issues/39)) ([effb9e6](https://github.com/haau3/haau3-python/commit/effb9e6f084c3255eb62a8c6c19f0e0bc2be2e22))

## [0.3.2](https://github.com/haau3/haau3-python/compare/v0.3.1...v0.3.2) (2026-10-29)


### Bug Fixes

* the API's spec at 1.0.0-preview.19 ([#37](https://github.com/haau3/haau3-python/issues/37)) ([51df8fa](https://github.com/haau3/haau3-python/commit/51df8fa9d7d4a74877f2568d73fe6fd727c1f5d3))

## [0.3.1](https://github.com/haau3/haau3-python/compare/v0.3.0...v0.3.1) (2026-10-29)


### Features

* the API's spec at 1.0.0-preview.18 ([#34](https://github.com/haau3/haau3-python/issues/34)) ([9d8f6a2](https://github.com/haau3/haau3-python/commit/9d8f6a2c23dd2ff918d7a54413ccbfbb6c1ef098))

## [0.3.0](https://github.com/haau3/haau3-python/compare/v0.2.3...v0.3.0) (2026-10-28)


### ⚠ BREAKING CHANGES

* a 403 is a ForbiddenError of its own, beside AuthError, which is a 401 only ([#30](https://github.com/haau3/haau3-python/issues/30))

### Features

* a 403 is a ForbiddenError of its own, beside AuthError, which is a 401 only ([#30](https://github.com/haau3/haau3-python/issues/30)) ([b8b25c1](https://github.com/haau3/haau3-python/commit/b8b25c1684ae663f37e9c2326915e0bb5608405e))
* mark_as_test_data labels a request and every resource in it as test data ([#32](https://github.com/haau3/haau3-python/issues/32)) ([6b79bf4](https://github.com/haau3/haau3-python/commit/6b79bf48e5a6a7bcb6d33e1e918c28dc1279ce12))
* the records a request carries, as the spec's examples show them, are typed as the resources they are ([#31](https://github.com/haau3/haau3-python/issues/31)) ([560fde2](https://github.com/haau3/haau3-python/commit/560fde27458910f384d8bebc0c9e02c24b1f650d))

## [0.2.3](https://github.com/haau3/haau3-python/compare/v0.2.2...v0.2.3) (2026-10-28)


### Features

* a 403 is a ForbiddenError that says why, and every answer and error carries its reason phrase ([#29](https://github.com/haau3/haau3-python/issues/29)) ([cefbe8c](https://github.com/haau3/haau3-python/commit/cefbe8c6dacb92b68507def78ae25de9a1f3786c))
* the API's spec at 1.0.0-preview.16 ([#27](https://github.com/haau3/haau3-python/issues/27)) ([18305fd](https://github.com/haau3/haau3-python/commit/18305fd0516016378ffea4c37e51ccfc22b9f90c))

## [0.2.2](https://github.com/haau3/haau3-python/compare/v0.2.1...v0.2.2) (2026-10-28)


### Features

* the API's spec at 1.0.0-preview.15 ([#24](https://github.com/haau3/haau3-python/issues/24)) ([aa26e05](https://github.com/haau3/haau3-python/commit/aa26e05f662b12e3da0e11237646f6edfc542fd8))


### Bug Fixes

* a call to the Sandbox's FHIR base sends and asks for FHIR JSON ([#25](https://github.com/haau3/haau3-python/issues/25)) ([f54f044](https://github.com/haau3/haau3-python/commit/f54f04443ab7f2b329c8e2e01fb56d1598fb0c1d))

## [0.2.1](https://github.com/haau3/haau3-python/compare/v0.2.0...v0.2.1) (2026-10-26)


### Features

* the API's spec at 1.0.0-preview.13 ([#21](https://github.com/haau3/haau3-python/issues/21)) ([1ba0ac3](https://github.com/haau3/haau3-python/commit/1ba0ac3e4896895197af4d0dadbdd5383e4d901a))

## [0.2.0](https://github.com/haau3/haau3-python/compare/v0.1.4...v0.2.0) (2026-10-23)


### ⚠ BREAKING CHANGES

* the API's spec at 1.0.0-preview.12 ([#16](https://github.com/haau3/haau3-python/issues/16))

### Features

* a header an operation declares is a keyword of its own ([#20](https://github.com/haau3/haau3-python/issues/20)) ([94e5ed2](https://github.com/haau3/haau3-python/commit/94e5ed2c7a4210bb80c927ef3d78b5bae24ba565))
* the API's spec at 1.0.0-preview.12 ([#16](https://github.com/haau3/haau3-python/issues/16)) ([303f24c](https://github.com/haau3/haau3-python/commit/303f24c5ba4118dccf99bf017a11fff2ced11c5b))

## [0.1.4](https://github.com/haau3/haau3-python/compare/v0.1.3...v0.1.4) (2026-10-20)


### Features

* the API's spec at 1.0.0-preview.6, with the batch's exclusions read from it ([#14](https://github.com/haau3/haau3-python/issues/14)) ([3c6734e](https://github.com/haau3/haau3-python/commit/3c6734e48048e947d38990c7ba18d68e8e7bc675))

## [0.1.3](https://github.com/haau3/haau3-python/compare/v0.1.2...v0.1.3) (2026-10-19)


### Bug Fixes

* the API's spec at 1.0.0-preview.4 ([#8](https://github.com/haau3/haau3-python/issues/8)) ([a7e59a2](https://github.com/haau3/haau3-python/commit/a7e59a2361e2d4e1e696dca5b0d55408bb6d512e))

## [0.1.2](https://github.com/haau3/haau3-python/compare/v0.1.1...v0.1.2) (2026-10-19)


### Features

* a code sample for every operation, and HAAU3_BASE_URL ([#6](https://github.com/haau3/haau3-python/issues/6)) ([f3c034e](https://github.com/haau3/haau3-python/commit/f3c034e6fe7e4d9044c13e27fd3e93d1cf770021))

## [0.1.1](https://github.com/haau3/haau3-python/compare/v0.1.0...v0.1.1) (2026-10-19)


### Features

* resources() yields every resource a FHIR search found, across its pages ([#4](https://github.com/haau3/haau3-python/issues/4)) ([db3c0e4](https://github.com/haau3/haau3-python/commit/db3c0e4e0bdadb025400f716fb3583ea171c6510))

## 0.1.0 (2026-10-19)


### Features

* the Python SDK for the haau3 platform API ([#1](https://github.com/haau3/haau3-python/issues/1)) ([345624b](https://github.com/haau3/haau3-python/commit/345624b96fd281f0d7d4b6c590a3de3b56f82d0e))
