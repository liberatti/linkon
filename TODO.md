Criar cadastro de usuario em oauth_controller.py

Workspace
- Invites (admin, collaborator)
- agents (linkon agents)
-- ingress_key
-- containers e portas
- Services
-- network
--- scope=workspace|public
--- name=aaaaa
--- endpoint:<ip publico>
--- service_endpoint: <vpnip>
--- protocolo=tcp/udp
--- container=xxx
--- port=3306
-- http/https
--- scope=workspace|public
--- name=aaaaa
--- endpoint:<ip publico>
--- sans=aaaaa.com
--- certificate=lets encrypt
--- protocolo=http
--- container=xxx
--- port=80s