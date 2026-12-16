# Deploying Heimdall on Azure (one Linux VM, Docker Compose)

```
 internet ──443──► Caddy (HTTPS) ──► backend :8000 (home, sign-in, app, agent)
                                                ├──► clinical    :8001
                                                └──► mammography :8002 (CPU)
```

Only Caddy is reachable from outside. The three services share a private Docker network.

> Research prototype, not a medical device. Use synthetic or fully de-identified data only, even behind the login.

## 1. Create the VM (Azure portal or CLI)

| Setting | Value |
|---|---|
| Image | Ubuntu Server 24.04 LTS |
| Size | `Standard_D4as_v5` (4 vCPU, 16 GB) recommended; `Standard_B4ms` for a cheaper demo. No GPU needed. |
| Disk | 64 GB |
| Inbound ports | 22 (SSH, your IP only), 80, 443 |
| DNS name label | e.g. `himdal-demo` → `himdal-demo.<region>.cloudapp.azure.com` |

With the Azure CLI:

```bash
az group create -n himdal-rg -l westeurope
az vm create -g himdal-rg -n himdal-vm --image Ubuntu2404 --size Standard_D4as_v5 \
  --os-disk-size-gb 64 --admin-username azureuser --generate-ssh-keys \
  --public-ip-address-dns-name himdal-demo
az vm open-port -g himdal-rg -n himdal-vm --port 80,443 --priority 900
```

Stop paying while you are not demoing: `az vm deallocate -g himdal-rg -n himdal-vm` (start again with `az vm start`).

## 2. Install

```bash
ssh azureuser@himdal-demo.westeurope.cloudapp.azure.com
git clone --recurse-submodules https://github.com/hassenmohamed-mezr/heimdall_it_all.git himdal
cd himdal
bash deploy/azure/setup_vm.sh      # installs Docker; log out/in once, then run it again
```

The second run fetches the submodules at their tested commits and the weights (about 180 MB, sha256-checked), and creates `deploy/azure/.env`.

## 3. Configure

```bash
nano deploy/azure/.env               # HIMDAL_DOMAIN=..., HIMDAL_AUTH_USER=..., HIMDAL_AUTH_HASH='...'
```

The site opens on a public home page; everything else needs the sign-in page (one username, a bcrypt hash of the password; the password itself is never stored). To set a new one: `bash deploy/azure/set_password.sh`.

Groq keys: after signing in, open Settings (gear icon) and add up to 10 keys; when one reaches its limit the next is used. They are saved on the VM in `deploy/azure/data/groq_keys.json`. A key in `GROQ_API_KEY` is optional.

## 4. Start

```bash
cd deploy/azure
docker compose up -d --build         # first build: 10-20 minutes
docker compose ps                    # all four "healthy"/"running"
```

Open `https://himdal-demo.westeurope.cloudapp.azure.com`, sign in, add a patient. The mammography model loads on CPU in a few minutes; each image then takes several seconds.

## Everyday commands (in `deploy/azure`)

| Task | Command |
|---|---|
| Logs | `docker compose logs -f backend` (or `mammography`, `clinical`, `caddy`) |
| Restart | `docker compose restart` |
| Stop | `docker compose down` |
| Update to the latest pushed version | `cd ../.. && git pull && git submodule update --init --recursive && cd deploy/azure && docker compose up -d --build` |
| Change the password | `bash set_password.sh && docker compose up -d backend` |

Patient records are kept in `deploy/azure/data/patients.json` on the VM (survives rebuilds; delete it to start clean). Certificates are kept in the `caddy_data` volume.

## Troubleshooting

- **No certificate / site does not open:** ports 80 and 443 must be open and `HIMDAL_DOMAIN` must be exactly the VM's DNS name. `docker compose logs caddy` says why.
- **"mammography" stays "starting":** the first model load on CPU is slow; wait up to 7 minutes. `docker compose logs mammography` shows `ready | device cpu`.
- **Chat says the language model is unavailable:** check `GROQ_API_KEY` in `.env`, then `docker compose up -d backend`.
