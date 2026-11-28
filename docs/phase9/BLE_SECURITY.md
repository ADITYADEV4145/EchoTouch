# BLE implementation and security boundary

BLE is compiled out by default. A BLE build requires a private per-device six-digit
PIN. The compile test uses an ephemeral dummy PIN solely in ignored build output;
it provisions no device. There is no shared/default production PIN. Never commit
provisioning keys, bonds or unredacted build commands containing a real PIN.

The selected Seeed nRF52 core bundles Bluefruit. Firmware requests MITM protection,
requires encrypted-MITM characteristic access, and checks connection secured and
bonded before copying command fragments. A headless device's private passkey must
be conveyed out of band during supervised provisioning; it has no physical display.
Possession of that secret authorizes pairing, not just the advertised name. Radio
is not an emergency-stop substitute. Bond revocation/reprovisioning and pairing
behavior must be qualified on the actual board/OS before physical use.

The host locks optional Bleak3.0.2. Its default security verifier supports Linux
BlueZ only: Paired,Trusted,Connected must all be true in system D-Bus, with exact
selected peer and expected device ID. Firmware enforces encrypted protected GATT
access in addition. The verifier deliberately fails closed on macOS/Windows until
an equivalent platform-specific evidence provider is qualified. Tests inject fake
verifiers/clients to exercise the boundary; that is not an actual security audit.
BlueZ backend device-path access is implementation-specific and pinned dependency
updates require revalidation. A CRC/device ID is not cryptographic attestation.

[Official Bleak documentation](https://bleak.readthedocs.io/en/stable/api/client.html)
describes pairing differences between platforms and the BlueZ MTU reporting limit.
The protocol uses20/20/6-byte fragments rather than assuming a larger MTU. Supported
host API: exact peer connect, secured service check, bounded command writes, separate
ACK/button notifications, timeout, STOP and close. No automatic scanning-selected
actuator, reconnect or replay. The diagnostic scan command lists advertisements
without pairing. New connections remain disarmed until explicitly enabled.

No BLE packet-delivery rate, pairing success, MITM resistance, over-the-air privacy,
radio latency, disconnect-to-off time or battery lifetime was measured. These are
hardware test gates, not failures concealed by a mock. The board/security source
interfaces were inspected and actual BLE firmware cross-compilation passed.
