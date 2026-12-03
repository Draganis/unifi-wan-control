# UniFi WAN Control

**Your internet. Your uplinks. Your choice.**

[![Add repository to Home Assistant](https://my.home-assistant.io/badges/hacs_repository.svg)](https://my.home-assistant.io/redirect/hacs_repository/?owner=Draganis&repository=unifi-wan-control&category=integration)

[![License: MIT](https://img.shields.io/badge/License-MIT-blue.svg)](LICENSE)
[![Version](https://img.shields.io/badge/version-0.1.0-orange.svg)](custom_components/unifi_wan_control/manifest.json)
[![Home Assistant](https://img.shields.io/badge/Home%20Assistant-2026.11+-41BDF5.svg)](https://www.home-assistant.io/)

UniFi WAN Control brings multi-WAN management directly into Home Assistant. Whether you have a fiber connection with an LTE backup, two internet providers, or a more elaborate homelab, you can monitor your uplinks and choose your preferred internet connection without opening the UniFi Network interface every time.

Built for a real-world home network with two mobile internet connections, this independent custom integration aims to make WAN management as accessible as the rest of your smart home.

## Features

- Automatic discovery of enabled WAN connections on a UniFi OS gateway.
- Native Home Assistant select entity for choosing the primary internet connection.
- WAN failover priority, latency and connectivity sensors.
- Configuration read-back after switching, with a best-effort rollback if the operation fails.
- Local authentication with your own UniFi credentials.
- No separate bridge, Docker container or cloud service required by the integration.
- German and English configuration dialogs.

## Installation

### Home Assistant Marketplace / HACS

1. Click the installation button at the top of this README.
2. Confirm adding this repository to your Home Assistant instance as an integration.
3. Download UniFi WAN Control if it is offered by the repository manager.
4. Restart Home Assistant.
5. Open **Settings → Devices & services → Add integration** and search for **UniFi WAN Control**.

The installation link has been confirmed to open the new Home Assistant Marketplace. This project is currently distributed as a custom repository, not as an approved entry in the default Marketplace catalog. A tagged release and catalog validation are still pending.

### Manual installation

Copy the entire `custom_components/unifi_wan_control` directory from this repository into your Home Assistant configuration directory under `custom_components/`. Restart Home Assistant, then add the integration through Settings.

## Configuration

| Setting | Description |
| --- | --- |
| Host | Local hostname or IPv4 address of your UniFi OS gateway |
| Port | HTTPS port, normally 443 |
| Username | Local UniFi account |
| Password | Password for the local account |
| Site | UniFi Network site identifier, normally `default` |
| Verify TLS | Enabled by default; disable only for a trusted local controller if its certificate cannot be verified |

Use a dedicated local account with the minimum permissions required to read network configuration and modify WAN priorities. Credentials are entered locally in Home Assistant and must never be included in an issue report or committed to GitHub.

## How WAN selection works

The integration reads the current WAN configuration and exposes the configured primary connection as a Home Assistant select entity. Choosing another connection requests a change to the primary and failover order while keeping enabled WAN interfaces enabled.

Version 0.1.0 supports a single-primary failover configuration. Active-active load balancing is not supported. The selected primary connection is a configuration preference, not necessarily the currently active traffic path during an outage.

The integration checks the resulting configuration after a write and attempts to restore the previous settings if verification fails. Rollback is best-effort, not an atomic transaction.

> [!WARNING]
> This is experimental software. Changing WAN priorities can interrupt internet access and existing connections. Test on a non-critical network or during a maintenance window, and ensure you have local access to your gateway before switching. If rollback cannot be verified, inspect the UniFi configuration manually.

## Compatibility and development status

- Intended for UniFi OS gateways using the local UniFi Network API.
- Initial development target: UniFi Dream Machine Pro and Home Assistant 2026.11.
- Other gateway models and software versions are not yet certified.
- Python syntax checks and an initial WAN-ordering smoke test have passed.
- Installation files and Home Assistant configuration checks have passed on the development instance.
- Live authentication, entity setup and WAN switching still require end-to-end testing.
- Reconfiguration of credentials through an options flow, automated CI validation, tagged releases and default Marketplace listing are planned.

## Contributing

Bug reports, compatibility feedback and pull requests are welcome. When reporting an issue, include your gateway model, UniFi OS and Network versions, Home Assistant version and a sanitized description of your WAN configuration. Never include credentials, cookies, tokens or private network details.

## License

Released under the [MIT License](LICENSE).

This community project is independent of Ubiquiti and Home Assistant and is not affiliated with or endorsed by either.
