# Sales Call Agent — Frontend

React + TypeScript + Vite + Tailwind CSS asosida qurilgan boshqaruv paneli.

## Sahifalar

| Yo'l | Sahifa | Vazifa |
|---|---|---|
| `/` | Dashboard | Statistika kartochkalari + oxirgi 10 ta qo'ng'iroq |
| `/send` | Qo'ng'iroq yuborish | Webhook formasi + avto-natija (4s kutib) |
| `/result/:callId` | Natija | To'liq tahlil — ball doirasi, xatolar, tavsiyalar |
| `/agents` | Sotuvchilar | Barcha sotuvchilar bo'yicha jadval |

## Ishga tushirish

```bash
cd frontend
npm install
npm run dev
# http://localhost:5173 da ochiladi
```

Backend `http://localhost:8000` da ishlayotgan bo'lishi kerak (`bash run_local.sh`
yoki `.\run_local.ps1` orqali mock rejimda).

## Konfiguratsiya

`.env.example` ni `.env.local` ga nusxalang va kerak bo'lsa o'zgartiring:

```bash
VITE_API_URL=http://localhost:8000
VITE_WEBHOOK_SECRET=test-secret-123
```

Agar `.env.local` yaratilmasa, default qiymatlar (`localhost:8000` va
`test-secret-123`) ishlatiladi.

## Texnologiyalar

- **React 18** + **TypeScript 5.5** — strict mode
- **Vite 5** — dev server va production build
- **Tailwind CSS 3.4** — utility-first stylelar
- **React Router 6** — sahifalararo navigatsiya
- **Axios** — backend bilan HTTP

## Loyiha strukturasi

```
frontend/
├── package.json, vite.config.ts, tailwind.config.js
├── index.html
└── src/
    ├── main.tsx, App.tsx, index.css
    ├── api/client.ts          ← axios instance + 6 ta API funksiya
    ├── types/index.ts         ← Backend modellariga mos TS turlar
    ├── utils/format.ts        ← Sana / raqam formatlash
    ├── components/
    │   ├── Layout.tsx         ← Sidebar + asosiy sahifa
    │   ├── Sidebar.tsx        ← 3 ta navigatsiya tugmasi
    │   ├── HealthIndicator.tsx ← Server holati (har 10s tekshiradi)
    │   ├── ScoreBadge.tsx     ← 0-100 ball, rangli (qizil/sariq/yashil)
    │   ├── ScoreCircle.tsx    ← SVG asosidagi katta ball doirasi
    │   ├── StatCard.tsx       ← Dashboard kartochka
    │   ├── IssueCard.tsx      ← Critical/warning/tip xato kartochka
    │   ├── StatusBadge.tsx    ← done/pending/error
    │   └── Spinner.tsx        ← Loading
    └── pages/
        ├── Dashboard.tsx
        ├── SendCall.tsx
        ├── Result.tsx
        └── Agents.tsx
```

## Build (production)

```bash
npm run build
# `dist/` papkasiga build qiladi (~234 KB JS, ~18 KB CSS)
```

## Backend yangi endpointlar (frontend uchun qo'shilgan)

Frontend ishlashi uchun backend API ga 3 ta yangi endpoint qo'shildi:

| Endpoint | Vazifa |
|---|---|
| `GET /dashboard/stats` | Bugungi qisqa statistika (cards) |
| `GET /calls?limit=10` | Oxirgi qo'ng'iroqlar (table) |
| `GET /agents` | Barcha sotuvchilar agregati |

Mock rejimda JSON faylni o'qib hisoblaydi, real rejimda PostgreSQL'da
SQL queries bilan ishlaydi.
