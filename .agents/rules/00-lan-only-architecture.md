# Rule 00: 100% LAN-Only Architecture (`komeco-connect-lan`)

1. **Zero Internet Dependency in Runtime Code**:
   - All active runtime code in `komeco_connect_lan/` (HA Addon) and `custom_components/komeco_connect/` MUST operate 100% over the local network (LAN).
   - Never import, re-enable, or add AWS Cognito, AWS IoT, API Gateway, or any external cloud endpoint in runtime code.
   - Do not add cloud SDK dependencies (`boto3`, `pycognito`, `pycryptodome` for cloud auth, etc.) to runtime manifests or Dockerfiles.

2. **Legacy Cloud Reference Policy**:
   - Historical cloud code is archived under `docs/legacy_cloud_reference/` (`api.py.legacy`, `realtime.py.legacy`).
   - Treat those files strictly as read-only schema/field documentation for AI agents and contributors.

3. **Device Scope & Open-Source Extensibility**:
   - **Primary Focus**: Komeco Gas Water Heater (`Aquecedor a gás`, `device_type = 4`).
   - **Community Extensibility**: Keep device definitions, protocol adapters, and entity mappings modular via a device registry so community contributors can add other Komeco devices (heat pumps, solar heaters, pressurizers, etc.) cleanly.
