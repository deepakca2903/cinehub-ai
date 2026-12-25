# Host CineHub while your PC is off

The root Dockerfile builds the React site and FastAPI together. Railway can run that image with a separate MySQL service. The local Compose setup continues to work as before.

## Use the dashboard when the Railway CLI cannot run

If Windows Application Control blocks `railway.exe`, use Railway's website with a GitHub repository. Keep the repository private if you want the source to stay private. Create an empty repository on GitHub, then from the CineHub project folder run the following commands, replacing the repository URL with yours.

```powershell
git init
git status --short
git add .
git commit -m "Prepare CineHub cloud deployment"
git branch -M main
git remote add origin https://github.com/YOUR-USERNAME/cinehub-ai.git
git push -u origin main
```

Before committing, confirm `.env` files and database backups do not appear in `git status`. They are excluded by `.gitignore`. On Railway, create a project from the GitHub repository and add a MySQL database. Follow the website variables in section 2 below. In the website service's Settings, generate a public domain with target port `8000`. Railway can deploy new commits automatically.

## Cost and limits

Railway's Free plan has no subscription and includes $5 of resource usage each month. Services can sleep and stop for the rest of the cycle if the allowance runs out. The free MySQL volume is limited to 0.5 GB. Check usage in the Railway dashboard. Choose Free and do not upgrade if you need to spend ₹0. This is best suited to a small demo, with no guaranteed continuous uptime.

## 1. Create the cloud project

Create an account at https://railway.com and sign in. From PowerShell in the CineHub project folder, install and sign in to the CLI.

```powershell
Set-Location "C:\Users\Lenovo\Desktop\CineHub-AI"
npm install -g @railway/cli
railway login
railway init
railway add --database mysql
railway add --service cinehub
railway open
```

Choose the Free plan in the dashboard. The MySQL service is the cloud database. The `cinehub` service is the website. If the database service has a name other than `MySQL`, use its actual name in the variable reference below.

## 2. Set the website variables

Open the `cinehub` service in Railway and add these variables in its Variables tab. Use the reference syntax as shown, replacing `MySQL` if the service has a different name.

```text
MYSQL_URL=${{MySQL.MYSQL_URL}}
JWT_SECRET_KEY=<a new random secret>
DEBUG=false
GROQ_API_KEY=<your Groq key, for AI chat>
TMDB_API_KEY=<your TMDB key, for movie lookups>
```

Generate the JWT secret locally with `python -c "import secrets; print(secrets.token_hex(32))"` and enter the result privately in the dashboard. Keep your API keys private. The cloud database starts empty. Existing local users and data stay on your PC unless you deliberately migrate them.

Railway Free does not support outbound SMTP. To send signup and password reset codes, configure a Resend account and verified sending domain, then add these variables to `cinehub`.

```text
RESEND_API_KEY=<your Resend API key>
EMAIL_FROM=CineHub AI <hello@your-verified-domain>
```

Resend's test sender only sends to the account owner. A verified sending domain is needed for other recipients. If you have no domain, email signup for other people remains unavailable until you have a working email sender. Local Compose can continue using Gmail SMTP.

## 3. Deploy and get the link

Return to PowerShell in the project root and run

```powershell
railway up --service cinehub
railway domain --service cinehub --port 8000
```

Apply any staged variable changes in the dashboard when prompted. Railway prints a public HTTPS address. Open it on your phone. The site runs in Railway after deployment even when your PC is off, subject to the free plan limits. If Railway sets a different `PORT`, use that port for the domain target.

## 4. Update later

After editing the project, run `railway up --service cinehub` again from the project root. The same domain points to the new deployment. Check the deployment logs in the dashboard if the build fails.

For an existing database, first export a local backup with `python scripts/backup-database.py`. Railway's `railway connect MySQL --tunnel-only` can connect Workbench to the cloud database for an intentional import. Importing a dump can replace tables, so only import into a fresh database or after backing up any cloud data. Keep the dump private.
