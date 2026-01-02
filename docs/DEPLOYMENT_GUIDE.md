# 🚀 Deployment Guide

Complete guide for deploying Market Data Collector to production.

## Deployment Options

### Option 1: GCP (Google Cloud Platform)
### Option 2: AWS (Amazon Web Services)
### Option 3: Azure
### Option 4: Any Linux VM

## GCP Deployment (Recommended)

### Step 1: Create VM Instance

```bash
gcloud compute instances create market-data-vm \
    --zone=asia-south1-a \
    --machine-type=e2-small \
    --image-family=ubuntu-2204-lts \
    --image-project=ubuntu-os-cloud \
    --boot-disk-size=20GB \
    --tags=http-server
```

### Step 2: SSH into VM

```bash
gcloud compute ssh market-data-vm --zone=asia-south1-a
```

### Step 3: Install Docker

```bash
# Update system
sudo apt-get update

# Install Docker
sudo apt-get install -y docker.io

# Add user to docker group
sudo usermod -aG docker $USER

# Logout and login again
exit
# SSH back in
```

### Step 4: Clone Repository

```bash
git clone https://github.com/YOUR_USERNAME/market-data-collector.git
cd market-data-collector
```

### Step 5: Configure

```bash
cp config/credentials.py.example config/credentials.py
nano config/credentials.py
# Fill in your credentials
```

### Step 6: Deploy

```bash
cd docker
docker-compose up -d
```

### Step 7: Verify

```bash
docker ps
docker logs -f market-data-collector
```

## AWS Deployment

### Step 1: Launch EC2 Instance

- AMI: Ubuntu 22.04 LTS
- Instance Type: t3.small
- Storage: 20GB
- Security Group: Allow SSH (22)

### Step 2: Connect

```bash
ssh -i your-key.pem ubuntu@your-ec2-ip
```

### Step 3: Follow GCP Steps 3-7

Same as GCP deployment from Step 3 onwards.

## Azure Deployment

### Step 1: Create VM

- Image: Ubuntu 22.04 LTS
- Size: Standard_B1s
- Disk: 20GB

### Step 2: Connect

```bash
ssh azureuser@your-vm-ip
```

### Step 3: Follow GCP Steps 3-7

## Production Checklist

### Security

- [ ] Use strong passwords
- [ ] Enable firewall
- [ ] Restrict SSH access
- [ ] Use SSH keys (not passwords)
- [ ] Keep credentials.py secure
- [ ] Rotate API keys regularly

### Monitoring

- [ ] Set up log rotation
- [ ] Monitor disk space
- [ ] Set up alerts
- [ ] Check health endpoint
- [ ] Monitor API usage

### Backup

- [ ] Backup data directory daily
- [ ] Backup credentials.py
- [ ] Test restore procedure
- [ ] Store backups off-site

### Performance

- [ ] Monitor CPU usage
- [ ] Monitor memory usage
- [ ] Monitor network usage
- [ ] Optimize token lists
- [ ] Clean old data files

## Automated VM Scheduling (Cost Optimization)

Save 70% costs by auto-starting/stopping VM:

```bash
# Create schedule
gcloud compute resource-policies create instance-schedule market-hours \
    --region=asia-south1 \
    --vm-start-schedule='30 8 * * 1-5' \
    --vm-stop-schedule='30 15 * * 1-5' \
    --timezone='Asia/Kolkata'

# Attach to VM
gcloud compute instances add-resource-policies market-data-vm \
    --resource-policies=market-hours \
    --zone=asia-south1-a
```

## Log Rotation

Create `/etc/logrotate.d/market-data`:

```
/home/YOUR_USER/market-data-collector/logs/*.log {
    daily
    rotate 7
    compress
    delaycompress
    missingok
    notifempty
}
```

## Backup Script

Create `scripts/backup.sh`:

```bash
#!/bin/bash
DATE=$(date +%Y%m%d)
BACKUP_DIR="/home/YOUR_USER/backups"
DATA_DIR="/home/YOUR_USER/market-data-collector/data"

mkdir -p $BACKUP_DIR
tar -czf $BACKUP_DIR/data-$DATE.tar.gz $DATA_DIR
find $BACKUP_DIR -name "data-*.tar.gz" -mtime +7 -delete
```

Add to crontab:
```bash
0 4 * * * /home/YOUR_USER/market-data-collector/scripts/backup.sh
```

## Monitoring Script

Create `scripts/health-check.sh`:

```bash
#!/bin/bash
STATUS=$(docker inspect --format='{{.State.Health.Status}}' market-data-collector)

if [ "$STATUS" != "healthy" ]; then
    echo "Container unhealthy! Status: $STATUS"
    # Send alert
    curl -X POST https://api.onesignal.com/notifications \
        -H "Authorization: Bearer YOUR_API_KEY" \
        -H "Content-Type: application/json" \
        -d '{
            "app_id": "YOUR_APP_ID",
            "included_segments": ["All"],
            "contents": {"en": "Container unhealthy!"}
        }'
fi
```

## Updating the System

```bash
cd market-data-collector
git pull
cd docker
docker-compose down
docker-compose build
docker-compose up -d
```

## Troubleshooting Production Issues

### High CPU Usage
```bash
docker stats market-data-collector
# Check if too many tokens
# Reduce token lists if needed
```

### High Memory Usage
```bash
docker exec market-data-collector ps aux
# Check for memory leaks
# Restart container if needed
```

### Disk Full
```bash
df -h
# Clean old data files
find data/tick_data -type d -mtime +30 -exec rm -rf {} \;
```

### Container Keeps Restarting
```bash
docker logs market-data-collector --tail 100
# Check for errors
# Verify credentials
# Check API limits
```

## Scaling

### Multiple Instruments

Deploy separate containers for different instruments:

```yaml
# docker-compose.yml
services:
  banknifty-collector:
    # ... config for Bank Nifty
  
  nifty-collector:
    # ... config for Nifty
```

### Load Balancing

Use multiple VMs with load balancer for high availability.

## Cost Optimization

### GCP
- Use preemptible instances (60% cheaper)
- Use instance scheduling
- Use committed use discounts

### AWS
- Use spot instances
- Use reserved instances
- Use auto-scaling

### General
- Clean old data regularly
- Compress log files
- Use smaller VM sizes
- Stop VM when not needed

## Support

For production issues:
- Check logs first
- Review troubleshooting guide
- Open GitHub issue
- Contact support

---

**Your production deployment is ready! 🎉**
