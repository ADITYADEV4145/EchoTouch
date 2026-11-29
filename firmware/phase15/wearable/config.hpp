#pragma once
// These defaults produce NO motor power and NO controllable BLE radio.
#ifndef ECHOTOUCH_PHYSICAL
#define ECHOTOUCH_PHYSICAL 0
#endif
#ifndef ECHOTOUCH_BLE
#define ECHOTOUCH_BLE 0
#endif
#define BUTTON_STATUS D0
#define BUTTON_CANCEL D1
#define DRIVER_ENABLE D2
#define MUX_RESET D3
// D4/SDA and D5/SCL are selected by the official XIAO board variant.
#ifndef ECHOTOUCH_NO_ACTUATION_BUILD
#define ECHOTOUCH_NO_ACTUATION_BUILD 0
#endif
#if ECHOTOUCH_NO_ACTUATION_BUILD
// Compile-test fixture values, unusable for actuation; no electrical approval implied.
#define ECHOTOUCH_ELECTRICAL_PROFILE_APPROVED 0
#define ECHOTOUCH_RATED_REG 0
#define ECHOTOUCH_CLAMP_REG 0
#endif
#if ECHOTOUCH_PHYSICAL
#ifndef ECHOTOUCH_ELECTRICAL_PROFILE_APPROVED
#error "Electrical validation and operator-approved motor profile required"
#endif
#if !ECHOTOUCH_ELECTRICAL_PROFILE_APPROVED && !ECHOTOUCH_NO_ACTUATION_BUILD
#error "Electrical profile must be approved"
#endif
#ifndef ECHOTOUCH_RATED_REG
#error "Verified DRV2605L rated-voltage register required"
#endif
#ifndef ECHOTOUCH_CLAMP_REG
#error "Verified DRV2605L overdrive-clamp register required"
#endif
#endif
#if ECHOTOUCH_BLE
#ifndef ECHOTOUCH_PRIVATE_BLE_PIN
#error "Provision a unique private six-digit PIN; no shared/default PIN"
#endif
#endif

#if ECHOTOUCH_PHYSICAL && !ECHOTOUCH_NO_ACTUATION_BUILD
#ifndef ECHOTOUCH_INDEPENDENT_CUTOFF_REVIEWED
#error "Independent cutoff and back-power review required; photographed boards have no verified EN"
#endif
#endif
