# Putting Gigframe online (free)

The plan uses three free services:

| What | Where | Why |
|---|---|---|
| The website (Django) | **Vercel** | Free, fast, and the link works worldwide |
| Database | **Supabase** Postgres | Vercel can't keep `db.sqlite3` |
| Uploaded files (avatars, CVs, gig images, NID…) | **Supabase** Storage (private bucket) | Vercel's disk is wiped |

You only need **two accounts**: Vercel and Supabase. Both are free and don't need a card.

---

## Step 1: Create the Supabase project

1. Go to https://supabase.com, choose **Start your project**, and sign in with GitHub.
2. Choose **New project**:
   - Name: `gigframe`
   - Database password: choose a strong one and **save it somewhere**
   - Region: **Southeast Asia (Singapore)**, which is closest to Bangladesh
3. Wait about 2 minutes for it to finish.

### 1a. Copy the database link
1. Click **Connect** at the top of the project.
2. Under **Transaction pooler**, copy the URI. It looks like
   `postgresql://postgres.abcd1234:[YOUR-PASSWORD]@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres`
3. Replace `[YOUR-PASSWORD]` with your database password. This full line is your **DATABASE_URL**.

### 1b. Create the storage bucket
1. In the left menu, open **Storage**, then **New bucket**.
2. Name: `gigframe-media`. Leave **Public bucket OFF**, so files stay private.
3. Open **Storage → Settings → S3 Connection** (sometimes called S3 Configuration). Copy:
   - **Endpoint**: this is your `AWS_S3_ENDPOINT_URL`
   - **Region**: this is your `AWS_S3_REGION_NAME`
4. On the same page, choose **New access key** and copy:
   - **Access key ID**: this is your `AWS_ACCESS_KEY_ID`
   - **Secret access key**: this is your `AWS_SECRET_ACCESS_KEY` (it's shown only once)

---

## Step 2: Copy your existing data to the cloud (optional)

Skip this step if you want the online site to start empty, or filled with demo data (see Step 5).

Run these in PowerShell inside `E:\Gigframe`.

**2a. Export your local database first** (before changing `.env`):

```powershell
$env:PYTHONUTF8=1; .\.venv\Scripts\python.exe manage.py dumpdata --natural-foreign -e contenttypes -e auth.permission -e admin.logentry -e sessions -o data.json
```

**2b. Add the cloud settings to your `.env` file.** Add these lines under what's already there:

```
DATABASE_URL=postgresql://postgres.xxxx:YOURPASSWORD@aws-0-ap-southeast-1.pooler.supabase.com:6543/postgres
AWS_STORAGE_BUCKET_NAME=gigframe-media
AWS_S3_ENDPOINT_URL=https://xxxx.storage.supabase.co/storage/v1/s3
AWS_S3_REGION_NAME=ap-southeast-1
AWS_ACCESS_KEY_ID=...
AWS_SECRET_ACCESS_KEY=...
```

**2c. Create the tables, load your data, and upload your files:**

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```
```powershell
.\.venv\Scripts\python.exe manage.py loaddata data.json
```
```powershell
.\.venv\Scripts\python.exe manage.py upload_media
```

> Supabase's free plan accepts files up to **50 MB**. `media/gig_videos/0814_2.mp4` (121 MB) is too
> big and will be reported as "not uploaded". Compress it, or that gig will show without its video.

**2d. Put a `#` in front of every line you added in 2b.** That way your computer goes back to using the local `db.sqlite3` and `media/` folder. If you leave them, your local copy will work directly on the live data.

Then delete `data.json`, because it contains your users' data.

---

## Step 3: Make a secret key

Run this and copy the long line it prints. That's your **DJANGO_SECRET_KEY**.

```powershell
.\.venv\Scripts\python.exe -c "from django.core.management.utils import get_random_secret_key as k; print(k())"
```

---

## Step 4: Deploy on Vercel

1. Make sure the deploy changes are on GitHub, merged into the **main** branch.
2. Go to https://vercel.com, sign up with **GitHub**, then choose **Add New… → Project**.
3. Pick **Gigframe-An-AI-powered-Freelance-Marketplace** and choose **Import**.
4. Framework Preset: **Other**. Leave the build settings as they are.
5. Open **Environment Variables** and add each of these (name on the left, value on the right):

| Name | Value |
|---|---|
| `DJANGO_SECRET_KEY` | from Step 3 |
| `DATABASE_URL` | from Step 1a |
| `AWS_STORAGE_BUCKET_NAME` | `gigframe-media` |
| `AWS_S3_ENDPOINT_URL` | from Step 1b |
| `AWS_S3_REGION_NAME` | from Step 1b |
| `AWS_ACCESS_KEY_ID` | from Step 1b |
| `AWS_SECRET_ACCESS_KEY` | from Step 1b |
| `SSLCOMMERZ_STORE_ID` | copy from your `.env` |
| `SSLCOMMERZ_STORE_PASSWORD` | copy from your `.env` |
| `EMAIL_HOST_USER` | copy from your `.env` |
| `EMAIL_HOST_PASSWORD` | copy from your `.env` |

6. Click **Deploy**. After a few minutes you get a link like `https://gigframe-xxxx.vercel.app`, which anyone in the world can open.
7. Optional: under **Settings → Domains** you can change it to something like `gigframe.vercel.app` if that name is free.

After this, every time you push to `main` on GitHub, the site updates by itself.

---

## Step 5: If you skipped Step 2 (empty database)

Put `DATABASE_URL` in `.env` (as in 2b), then run:

```powershell
.\.venv\Scripts\python.exe manage.py migrate
```
```powershell
.\.venv\Scripts\python.exe manage.py seed_data
```
```powershell
.\.venv\Scripts\python.exe manage.py createsuperuser
```

Then put a `#` in front of `DATABASE_URL` again.

---

## Good to know

- **Upload size limit:** Vercel accepts at most **4.5 MB per upload**, so large gig videos or big files
  can't be uploaded on the live site. Images, CVs and normal documents are fine.
- **First visit after a quiet period** can take a few seconds. The first AI match after that also
  downloads the AI model (about 90 MB), which takes 5–10 seconds once.
- **Supabase pauses free projects after 7 days without activity.** The site pings itself once a
  day (`/healthz/`, set up in `vercel.json`) to prevent this.
- **Payments** stay in SSLCommerz **sandbox (test) mode**, so no real money moves.
- **Private files:** uploads are served through links that expire after 1 hour, so NID documents and CVs
  aren't publicly readable.
- **Running it on your computer** works the same as before:
  `.\.venv\Scripts\python.exe manage.py runserver`
