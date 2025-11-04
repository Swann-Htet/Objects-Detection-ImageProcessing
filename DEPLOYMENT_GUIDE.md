# 🚀 Deployment Guide for AI Vision Studio

## Server Details
- **IP Address**: 139.59.113.53
- **Application**: AI Vision Studio (Image Processing & Object Detection)
- **Port**: 5000
- **Process Manager**: PM2

## Prerequisites

### On Your Local Machine:
1. SSH access to the server
2. SCP/SFTP capabilities

### On Server (139.59.113.53):
1. Python 3.8+ installed
2. Node.js and npm installed (for PM2)
3. Directory: `/var/www/ImageProcessing`

## Quick Deployment

### Option 1: Automated Deployment (Recommended)

```bash
# Make deploy script executable
chmod +x deploy.sh

# Run deployment
./deploy.sh
```

### Option 2: Manual Deployment

#### Step 1: Connect to Server
```bash
ssh root@139.59.113.53
```

#### Step 2: Create Application Directory
```bash
mkdir -p /var/www/ImageProcessing
cd /var/www/ImageProcessing
```

#### Step 3: Upload Files
From your local machine:
```bash
# Upload application files
scp -r web_app.py templates utils requirements.txt ecosystem.config.js *.pt root@139.59.113.53:/var/www/ImageProcessing/
```

#### Step 4: Install Dependencies
On server:
```bash
cd /var/www/ImageProcessing

# Install Python dependencies
pip3 install -r requirements.txt

# Install PM2 globally
npm install -g pm2
```

#### Step 5: Start with PM2
```bash
# Start application
pm2 start ecosystem.config.js

# Save PM2 process list
pm2 save

# Enable PM2 startup on boot
pm2 startup systemd
```

#### Step 6: Configure Firewall (if needed)
```bash
# Allow port 5000
ufw allow 5000/tcp

# Check firewall status
ufw status
```

## PM2 Management Commands

### View Application Status
```bash
pm2 status
```

### View Logs
```bash
# Real-time logs
pm2 logs ai-vision-studio

# Last 100 lines
pm2 logs ai-vision-studio --lines 100

# Error logs only
pm2 logs ai-vision-studio --err
```

### Restart Application
```bash
pm2 restart ai-vision-studio
```

### Stop Application
```bash
pm2 stop ai-vision-studio
```

### Start Application
```bash
pm2 start ai-vision-studio
```

### Delete Application
```bash
pm2 delete ai-vision-studio
```

### Monitor Resources
```bash
pm2 monit
```

## Nginx Configuration (Optional - For Port 80/443)

If you want to access via port 80 or set up SSL:

```nginx
server {
    listen 80;
    server_name 139.59.113.53;

    location / {
        proxy_pass http://localhost:5000;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection 'upgrade';
        proxy_set_header Host $host;
        proxy_cache_bypass $http_upgrade;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
    }
}
```

Save to `/etc/nginx/sites-available/ai-vision-studio` and enable:
```bash
sudo ln -s /etc/nginx/sites-available/ai-vision-studio /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## Accessing the Application

Once deployed, access your application at:
- **Direct**: http://139.59.113.53:5000
- **With Nginx**: http://139.59.113.53 (port 80)

## Troubleshooting

### Application not starting?
```bash
# Check logs
pm2 logs ai-vision-studio

# Check Python version
python3 --version

# Verify dependencies
pip3 list
```

### Port already in use?
```bash
# Check what's using port 5000
lsof -i :5000

# Kill the process
kill -9 <PID>
```

### Permission issues?
```bash
# Fix ownership
chown -R $USER:$USER /var/www/ImageProcessing

# Fix permissions
chmod -R 755 /var/www/ImageProcessing
```

## File Structure on Server

```
/var/www/ImageProcessing/
├── web_app.py              # Main Flask application
├── ecosystem.config.js     # PM2 configuration
├── requirements.txt        # Python dependencies
├── yolo11n.pt             # YOLO model
├── templates/
│   └── index.html         # Frontend
├── utils/
│   ├── __init__.py
│   ├── preprocessing.py
│   ├── video_processing.py
│   └── visualization.py
├── data/
│   ├── input/             # Uploaded images
│   └── output/            # Processed images
├── models/                # Additional models
└── logs/
    ├── err.log           # Error logs
    ├── out.log           # Output logs
    └── combined.log      # Combined logs
```

## Security Recommendations

1. **Change default SSH port**
```bash
sudo nano /etc/ssh/sshd_config
# Change Port 22 to something else
sudo systemctl restart sshd
```

2. **Setup firewall**
```bash
ufw enable
ufw allow 22/tcp
ufw allow 5000/tcp
ufw status
```

3. **Use SSH keys instead of passwords**
4. **Regular updates**
```bash
apt update && apt upgrade -y
```

5. **Setup SSL with Let's Encrypt** (if using domain)
```bash
sudo apt install certbot python3-certbot-nginx
sudo certbot --nginx -d yourdomain.com
```

## Monitoring

### Check Application Health
```bash
# CPU and Memory usage
pm2 monit

# Detailed info
pm2 info ai-vision-studio
```

### Setup Notifications (Optional)
```bash
# Install PM2 keymetrics
pm2 link <secret> <public>
```

## Backup

### Backup Application Data
```bash
# Create backup
tar -czf ai-vision-backup-$(date +%Y%m%d).tar.gz /var/www/ImageProcessing

# Download backup
scp root@139.59.113.53:/root/ai-vision-backup-*.tar.gz ./
```

## Support

For issues or questions:
1. Check logs: `pm2 logs ai-vision-studio`
2. Check application status: `pm2 status`
3. Verify dependencies: `pip3 list`
4. Check port availability: `netstat -tulpn | grep 5000`

---

**Last Updated**: November 4, 2025
**Application Version**: 1.0
**Server**: 139.59.113.53:5000
