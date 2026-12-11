# Shohjahon Control Center

Portfolio bilan bog‘langan alohida Flask platformasi: kontakt murojaatlari, admin dashboard va sahifa ko‘rishlar statistikasi.

## Muhim xavfsizlik
- Admin kirishi Google OAuth orqali.
- Faqat `ADMIN_EMAIL` qiymatiga mos va Google tomonidan tasdiqlangan emailga ruxsat beriladi.
- `SECRET_KEY`, Google client secret va boshqa maxfiy qiymatlarni GitHub kodiga yozmang.
- Hozirgi statistikalar umumiy sahifa ko‘rishlarini hisoblaydi; foydalanuvchini yashirin kuzatmaydi.
- Demo raqamlar yo‘q: dashboard faqat bazadagi haqiqiy yozuvlarni ko‘rsatadi.

## Render sozlamalari
Render Blueprint orqali `render.yaml` ni deploy qiling. Keyin Environment bo‘limida quyidagilarni to‘ldiring:
- `ADMIN_EMAIL`: faqat admin sifatida ishlatiladigan Google emailingiz
- `GOOGLE_CLIENT_ID`
- `GOOGLE_CLIENT_SECRET`
- `SECRET_KEY` Render tomonidan yaratiladi
- `DATABASE_URL` Render PostgreSQL orqali ulanadi

## Google OAuth sozlash
Google Cloud Console → APIs & Services → Credentials:
1. OAuth consent screen ni sozlang.
2. Web application turidagi OAuth Client ID yarating.
3. Authorized JavaScript origins: `https://YOUR-SERVICE.onrender.com`
4. Authorized redirect URI: `https://YOUR-SERVICE.onrender.com/auth/callback`
5. Client ID va Client Secret ni Render Environment ga kiriting.

Google OAuth test rejimida bo‘lsa, admin Google akkauntini Test users ro‘yxatiga qo‘shing. Ommaga ochiq qilishdan oldin Google consent-screen talablarini tekshiring.

## Portfolio bilan bog‘lash
Portfolio saytingizdagi navigatsiyaga yangi Render URL ni oddiy havola sifatida qo‘shing. Portfolio GitHub Pages bo‘lib qoladi; admin backend Render’da ishlaydi.

## Ishga tushirish
`pip install -r requirements.txt`
`flask --app app init-db`
`flask --app app run`
