# Site ko live karne ki poori guide

Kharcha: ₹0. Database **MongoDB Atlas** par, website aur backend dono ek saath **Render** par.

```
Log ka phone / laptop  ->  Render (website + backend + AI)  ->  MongoDB Atlas (database)
```

Buttons ke naam 25 December 2026 ke hisaab se hain. Website badle to naam thode alag ho sakte hain.

## Kaunsi file kya karti hai

Ye sab pehle se bani hui hain. Deploy ke liye inhe badalna nahi hai.

| File | Kaam |
| --- | --- |
| `render.yaml` | Render ko batati hai ki kya chalana hai: free plan, Singapore, kaunsi settings |
| `Dockerfile` | Website banati hai, Python lagati hai, AI models download karti hai, app chalu karti hai |
| `.dockerignore` | Server par sirf zaroori files jaane deti hai. `.env` kabhi nahi jaati |
| `env.example` | Settings ke sirf naam. Asli values isme kabhi nahi |
| `backend/scripts/check_database.py` | Batati hai ki database juda hai ya nahi |

## Teen niyam

1. Password, Atlas ki string ya koi secret **GitHub, chat ya screenshot mein kabhi nahi**.
2. Laptop ki values sirf `.env` mein. Live site ki values sirf Render ke page par.
3. Live site aur laptop ke database ka naam **alag**: live `kumbh_suraksha`, laptop `kumbh_local`.
   Isse laptop ka test data live site mein nahi aata. Atlas ka cluster dono ke liye ek hi chalega.

---

## Hissa 1: Atlas (database)

Cluster pehle se bana hai to seedha step 3 par jao.

1. https://cloud.mongodb.com par login karo. **Create** > **Free (M0)** > region **Singapore** > **Create**.
2. **Database user** banao. Password ke liye Atlas wala lamba, apne aap bana password lo, aur use password
   manager mein rakho. Ye Gmail ka password nahi hai.
3. **Network Access** (ya IP Access List) mein `0.0.0.0/0` jodo, yaani "Allow access from anywhere".
   Render free ka address badalta rehta hai, isliye ye zaroori hai. Iske baad database ka taala sirf password
   hai, to password lamba hi rakhna.
4. **Connect** > **Drivers** se string copy karo. Wo `mongodb+srv://` se shuru hoti hai.
5. `<db_password>` ki jagah asli password likho. `<` aur `>` bhi hatao. Password mein `@ : / #` ho to string
   toot jaati hai, isliye sirf akshar aur number wala password lo.

Laptop se parakhna ho to (`.env` bhari honi chahiye):

```powershell
cd D:\kumbhAi\backend; .venv\Scripts\python -m scripts.check_database
```

`CONNECTED` aana chahiye.

## Hissa 2: Render (website)

1. Pehle dekho ki naya code GitHub par hai. Neeche wali command mein `main...origin/main` ke aage `ahead` nahi
   likha hona chahiye:

   ```powershell
   cd D:\kumbhAi; git status -sb
   ```

2. https://render.com par **GitHub** se sign in karo, **Satwaj** wale account se.
3. **New** > **Blueprint** dabao, phir `Kumbh-Ai` repo ke saamne **Connect**. Repo na dikhe to Render ko GitHub
   par us repo ki permission do.
4. Blueprint ka koi bhi naam do. Branch **main**. Blueprint Path khaali ya `render.yaml`.
5. Render teen values poochega:

   | Naam | Kya daalna hai |
   | --- | --- |
   | `MONGODB_URL` | Atlas wali poori string |
   | `DEMO_ADMIN_PASSWORD` | Police dashboard ka naya, lamba password |
   | `DEMO_FIELD_PASSWORD` | Field team ka naya, alag password |

   Render ye values sirf pehli baar poochta hai. Baad mein service ke **Environment** page par milengi.
   `JWT_SECRET` aur `SIGNING_SECRET` Render khud banata hai, unhe chhedna nahi.
6. Plan **Free** dikhna chahiye. Paise wala plan ya card maange to ruk jao aur pehle poochho.
7. **Deploy Blueprint** dabao. Pehla build kai minute le sakta hai, kyunki sab kuch pehli baar download hota hai.
8. Service **Live** dikhe to upar wala `https://....onrender.com` link kholo.

Zones, hospitals, teams aur demo accounts app khud bhar deti hai. Koi command nahi chalani.

## Hissa 3: Live hone ke baad jaanch

Pehli line mein apna link daalo, phir dono chalao:

```powershell
$site = "https://APNA-LINK.onrender.com"
```

```powershell
Invoke-RestMethod "$site/api/v1/health" | ConvertTo-Json
```

`status`, `database` aur chaaron `models` mein `ok` hona chahiye. Shuru ke 1-2 minute models `unavailable`
dikhna normal hai, kyunki site pehle khulti hai aur AI baad mein load hota hai.

Phir haath se dekho:

- [ ] Public site phone par khulti hai aur zones ke number dikhte hain
- [ ] English, Hindi, Marathi teeno badalte hain
- [ ] `/control` par `admin@demo.local` se login hota hai
- [ ] **Ramkund surge** dabane par numbers bina refresh ke badalte hain
- [ ] `/field` par `medical@demo.local` se login hota hai
- [ ] Phone se complaint bhejo, wo dashboard par aati hai, aur team bhejne par field screen par dikhti hai
- [ ] **Phone demo** page ka QR doosre phone se khulta hai aur ginti badhti hai
- [ ] Dashboard ke **Camera** page par camera chalta hai (free server par dheema)

QR hamesha **live site** ke dashboard se banao. Laptop par bana QR live site par kaam nahi karega.

---

## Naya code live karna

`render.yaml` mein auto deploy band hai, taaki demo ke beech site restart na ho.

1. Code GitHub par push karo.
2. Render par service kholo > **Manual Deploy** > **Deploy latest commit**.

Naye code mein gadbad ho to service ke **Events** mein purane deploy par **Rollback** dabao.

Ek apvaad: `render.yaml` khud badli ho to push karte hi Render deploy kar sakta hai. Ye bhi rokna ho to
Blueprint ke **Settings** mein **Auto Sync** ko **No** karo.

## Password ya string badalni ho

Render > service > **Environment** > value badlo > save karke deploy karo. Demo password badalne par agli start
par naya password lag jaata hai. `SIGNING_SECRET` badla to purane print kiye zone QR band ho jayenge.

String ya password galti se kahin dikh gaya ho to **turant** Atlas mein database user ka password badlo, phir
Render aur `.env` dono mein nayi string daalo.

## Free plan ki hadd

| Baat | Matlab |
| --- | --- |
| 15 minute koi na aaye to site so jaati hai | Agli baar khulne mein lagbhag 1 minute, AI ko thoda aur |
| Sone ke baad simulator subah se shuru hota hai | Complaints, alerts aur accounts Atlas mein bache rehte hain |
| 512 MB memory, 0.1 CPU | Camera aur Plan Finder laptop se kaafi dheeme |
| Mahine ke 750 ghante | Ek site ke liye kaafi hai |
| Email ke ports (25, 465, 587) band | **Live site se email alert nahi jayega.** Laptop se ja sakta hai |
| Atlas: 0.5 GB, 100 kaam har second | Is project ke liye kaafi hai |
| Atlas 30 din tak bilkul use na ho to ruk jaata hai | Atlas par jaakar **Resume** dabao |

## Demo wale din

1. 10 minute pehle site kholo, taaki wo jaag jaye aur AI load ho jaye.
2. `/api/v1/health` mein sab `ok` dekho.
3. Dashboard par **Reset demo** dabao. Isse saari purani complaints, alerts aur cases hat jaate hain.
4. Demo khatam hone tak ek tab khula rakho, taaki site soye nahi.
5. Us din naya code deploy mat karo. Ek recorded video backup mein rakho.

## Kuch galat ho to

Pehle Render par service ke **Logs** dekho. Screenshot kisi ko bhejne se pehle dekh lo ki usme koi password nahi hai.

| Kya dikh raha hai | Kya karna hai |
| --- | --- |
| `Check these settings in .env: ... missing` | Render ke **Environment** mein wahi naam wali value khaali hai. Bharo |
| `The database does not answer` | Atlas Network Access mein `0.0.0.0/0` nahi hai, ya cluster ruka hua hai |
| `The database refused the user name or password` | `<db_password>` nahi badla, ya password galat hai |
| `MONGODB_URL is not a correct address` | String adhuri hai, ya password mein `@ : / #` hai |
| Site khuli par zones khaali | 1-2 minute ruko. Phir bhi khaali ho to upar ki teen database wali baatein dekho |
| Login nahi ho raha | Email poora likho (`admin@demo.local`) aur Render wala password daalo, laptop wala nahi |
| `This website may not use the API` | `onrender.com` wale asli link se hi kholo |
| Build beech mein ruk gaya (`Read timed out`) | **Manual Deploy** dobara dabao |
| "Live updates paused" patti | Internet dekho. Site khud dobara judti hai |

---

## Laptop par chalana

Do terminal chahiye. Terminal 1:

```powershell
cd D:\kumbhAi\backend; .venv\Scripts\python -m uvicorn app.main:create_app --factory --port 8000
```

Terminal 2:

```powershell
cd D:\kumbhAi; npm --prefix frontend run dev
```

Phir http://localhost:5180 kholo. WiFi badalne par database na jude to Atlas ke Network Access mein apna naya IP
jodo.
