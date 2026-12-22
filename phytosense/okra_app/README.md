# PhytoSense (website)

A pastel green web app that finds each okra pod in a photo and labels it **Under-mature**, **Mature** or **Over-mature**, with harvest advice. Users sign up, log in, upload photos, files or whole folders, and see every result on their own dashboard.

## Pages

The website has the same look as the PhytoSense phone app: your logo, the green gradient, rounded pill buttons, and light or dark mode.

| Page | What it does |
| --- | --- |
| Welcome | Logo, **Get Started** (sign up) and **Log in** |
| Sign up | Name, email, password (at least 6 characters) |
| Log in | Email and password |
| Home | Greeting, **Start a check**, pods checked and ready today, your 3 latest checks, maturity guide |
| Dashboard | Totals, pods by stage, pods per day, saved result cards with photos, filters, delete, and CSV download |
| Check (green centre button) | Camera, Gallery, Files / ZIP or Folder. Press **Check pods**: each pod is boxed and every result is saved |
| Settings | Profile, Light / Dark mode, default confidence, About, and **Log out** |

After logging in, the bar at the bottom has **Home**, **Dashboard**, the green **Check** button in the middle, and **Settings**.

## Files

| File | What it is |
| --- | --- |
| `app.py` | The pages and the bottom bar |
| `styles.py` | The PhytoSense design, light and dark |
| `assets/phytosense_logo.png` | The logo |
| `okra_logic.py` | Detection helpers: reading the model output, drawing boxes, advice, reading uploads and zips |
| `db.py` | The database: user accounts and saved results (SQLite or Firebase Firestore) |
| `model/best.pt` | **Your trained model. Copy it here yourself** (step 1) |
| `.streamlit/config.toml` | Theme colours and upload size limit |
| `.streamlit/secrets.toml.example` | Template for Firebase settings |
| `requirements.txt`, `packages.txt` | Packages to install (needs Streamlit 1.43 or newer) |

## 1. Add your model

Copy `best.pt` from Google Drive (`okra_yolo_runs/train/weights/best.pt`) into the `model` folder, so the path is `model/best.pt`. The app is set to image size 512, matching your Roboflow export; change `IMG_SIZE` in `app.py` if you trained at another size.

## 2. Run it on your laptop

Needs Python 3.10, 3.11 or 3.12.

```
cd okra_app
pip install -r requirements.txt
streamlit run app.py
```

It opens at http://localhost:8501. Accounts and results are saved in `okra.db` in the app folder. You don't need to set anything up for that.

## 3. Database

The app picks its database automatically:

| | SQLite (default) | Firebase Firestore |
| --- | --- | --- |
| Set-up | None | Add Firebase settings (below) |
| Where data lives | `okra.db` in the app folder | Your Firebase project, online |
| Good for | Running on your laptop, demos | The online version: data stays after restarts and redeploys |

The sidebar shows which one is in use ("Data stored in: ...").

**Stored data**
- `users`: id, name, email, password hash and salt, created time. Passwords are never stored, only a salted PBKDF2-SHA256 hash.
- `checks`: id, user id, time, photo name, pod counts per stage, each pod's stage, confidence and box, and the result photo (compressed JPEG).

**To use Firebase Firestore**
1. In the Firebase console, create a project, then open **Build → Firestore Database → Create database**.
2. Open **Project settings → Service accounts → Generate new private key**. This downloads a `.json` file. Keep it private.
3. Copy `.streamlit/secrets.toml.example` to `.streamlit/secrets.toml` and fill in the values from the `.json` file.
4. Restart the app. The sidebar should say "Data stored in: Firebase Firestore".

## 4. Put it online (free): Streamlit Community Cloud

1. Create a GitHub repository and upload everything in this folder, **including `model/best.pt`**. `.gitignore` keeps `secrets.toml` and `okra.db` out.
2. Go to share.streamlit.io, sign in with GitHub, click **Create app**, and choose your repository with main file `app.py`.
3. In **Advanced settings**, choose Python 3.11 or 3.12. If you use Firebase, paste the contents of your `secrets.toml` into the **Secrets** box.
4. Click **Deploy**.

Use Firebase for the online version. Streamlit Cloud can reset files when the app restarts, so an online `okra.db` would lose its accounts and results.

## Notes

- **Folder upload:** the Folder tab lets you pick a folder in Streamlit versions that support it. Otherwise, zip the folder and upload the `.zip`. Up to 60 photos are checked per upload.
- **Phone camera:** phone browsers only allow the camera on https sites, so use the online version on phones.
- **Staying logged in:** refreshing the page logs you out. This keeps the app simple; for a production app, Firebase Authentication would be the next step.
- **Advice wording:** edit `ADVICE` in `okra_logic.py`.
