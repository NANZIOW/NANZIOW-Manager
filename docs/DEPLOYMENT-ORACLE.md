# Deployment on an Oracle Cloud Always Free VM

This is an optional deployment path for a small, always-on NANZIOW Manager instance. It uses a Linux VM, a persistent local filesystem, systemd and Caddy for HTTPS. It does not require Docker.

## Before creating the cloud account

Oracle's Always Free compute and block-storage allowances are intended to remain free within published limits, but availability depends on capacity and region. Account registration requires a supported credit/debit card for identity verification; Oracle says temporary authorization holds may occur. Review the current terms and billing details yourself before proceeding. Never upgrade to a paid account or provision paid resources unless you deliberately choose to.

Official information:
- Oracle Always Free resources: https://docs.oracle.com/en-us/iaas/Content/FreeTier/freetier_topic-Always_Free_Resources.htm
- Oracle Free Tier FAQ and payment verification: https://www.oracle.com/cloud/free/faq/

Choose an Always Free eligible Ubuntu image/shape in your home region. The free Ampere A1 shape is ARM64; Ubuntu's Python packages and this project's dependencies should be installed for the VM's architecture. Capacity is not guaranteed in every region. Do not select paid shapes, paid storage beyond the free allowance, or upgrade the account just to work around capacity.

## Network and DNS

1. Assign a stable public IP to the VM.
2. Create a DNS A record for a hostname you control, pointing to that IP. Do not use the example hostname below.
3. In the OCI network security list/NSG and the VM firewall, allow inbound TCP 22 (preferably restricted to your IP), 80 and 443.
4. Do not open TCP 8000 publicly. The API listens only on 127.0.0.1 and Caddy is the public HTTPS entry point.
5. Do not expose Kodi ports or JSON-RPC.

## Install the application

The commands below assume Ubuntu and a DNS name you control. Run them on the VM over SSH.

Install Python, Git and build prerequisites:

```bash
sudo apt update
sudo apt install -y git python3 python3-venv python3-pip
```

Create a service account, clone the public repository, create a virtual environment and install dependencies:

```bash
sudo useradd --system --home /opt/nanziow-manager --shell /usr/sbin/nologin nanziow
sudo git clone https://github.com/NANZIOW/NANZIOW-Manager.git /opt/nanziow-manager
sudo python3 -m venv /opt/nanziow-manager/.venv
sudo /opt/nanziow-manager/.venv/bin/python -m pip install --upgrade pip
sudo /opt/nanziow-manager/.venv/bin/pip install -r /opt/nanziow-manager/backend/requirements.txt
sudo mkdir -p /var/lib/nanziow-manager/packages
sudo chown -R nanziow:nanziow /var/lib/nanziow-manager
```

Create the private environment file. Generate a unique token; do not use the example placeholder:

```bash
sudo sh -c 'umask 077; printf "NANZIOW_ADMIN_TOKEN=%s\\n" "$(openssl rand -hex 32)" > /etc/nanziow-manager.env'
sudo sh -c 'cat >> /etc/nanziow-manager.env <<EOF
NANZIOW_DATABASE=/var/lib/nanziow-manager/nanziow.sqlite3
NANZIOW_PACKAGE_DIR=/var/lib/nanziow-manager/packages
NANZIOW_DASHBOARD_DIR=/opt/nanziow-manager/dashboard
NANZIOW_POLL_INTERVAL=30
EOF'
sudo chmod 600 /etc/nanziow-manager.env
sudo chown root:root /etc/nanziow-manager.env
```

Install and start the systemd service:

```bash
sudo install -o root -g root -m 0644 /opt/nanziow-manager/deploy/nanziow-manager.service /etc/systemd/system/nanziow-manager.service
sudo systemctl daemon-reload
sudo systemctl enable --now nanziow-manager
sudo systemctl status nanziow-manager --no-pager
```

Check the local health endpoint on the VM:

```bash
curl http://127.0.0.1:8000/health
```

## Enable HTTPS with Caddy

Install Caddy using its official Ubuntu/Debian package instructions: https://caddyserver.com/docs/install

Copy and edit the example configuration:

```bash
sudo cp /opt/nanziow-manager/deploy/Caddyfile.example /etc/caddy/Caddyfile
sudo nano /etc/caddy/Caddyfile
```

Replace `manager.example.com` with the DNS hostname whose A record points to this VM. Then validate and reload:

```bash
sudo caddy validate --config /etc/caddy/Caddyfile
sudo systemctl reload caddy
```

Caddy needs inbound TCP 80 and 443 to obtain and renew the certificate. Once DNS has propagated, open `https://YOUR-HOSTNAME/` in a browser. Configure every Kodi agent with this exact HTTPS base URL.

## Verify persistence and service health

- `/var/lib/nanziow-manager/nanziow.sqlite3` stores devices, commands and package metadata.
- `/var/lib/nanziow-manager/packages/` stores uploaded add-on ZIP files.
- Both paths are outside the application checkout and survive code updates/redeployments as long as the VM's boot/block volume is retained.
- Back up the database and package directory together, and test restoring them.
- Check service logs with `sudo journalctl -u nanziow-manager -n 100 --no-pager`.
- Check Caddy logs with `sudo journalctl -u caddy -n 100 --no-pager`.

## Updating the application

Back up the data directory first. Then update the checkout and dependencies:

```bash
cd /opt/nanziow-manager
sudo git pull --ff-only
sudo /opt/nanziow-manager/.venv/bin/pip install -r backend/requirements.txt
sudo systemctl restart nanziow-manager
sudo systemctl status nanziow-manager --no-pager
```

The service runs as the unprivileged `nanziow` account and can write only to its data directory. Keep the environment file private and never commit it to GitHub.

## Important limitations

- This guide prepares the deployment but does not create an Oracle account, provision a VM, configure DNS, or publish the service.
- Always Free availability and resource capacity can change; Oracle may reclaim resources under its policies. Review the current provider terms.
- A public hostname/domain is needed for Caddy-managed HTTPS. The domain itself may have a separate cost.
- Kodi may still need a person at the TV to confirm an add-on installation.
