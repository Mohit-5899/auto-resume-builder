# career-autopilot — landing page

The marketing site for [career-autopilot](https://github.com/Mohit-5899/auto-resume-builder).

## Stack

- Next.js 16 (App Router, Turbopack)
- React 19
- Tailwind CSS v4 (CSS-first config in `globals.css`)
- Fonts: Instrument Serif + JetBrains Mono via `next/font`
- Single-page editorial design — no client routing needed

## Design system

- Palette: warm ink, bone, citron, rule
- Type pairing: italic display serif + monospace machinery
- Numbered sections with Roman numerals (I…IX)
- ASCII flow diagrams as decoration
- Animations: staggered text reveal on hero, marquee on tech stack, pulsing status widget

## Develop

```bash
cd portfolio
npm install
npm run dev      # localhost:3000
```

## Deploy to Vercel

```bash
# from this directory
npx vercel link        # link to your Vercel account
npx vercel --prod      # deploy to production
```

Or push the parent repo to GitHub and import it in the Vercel dashboard with **Root Directory = `portfolio`**.

## Adding the resume sample

Drop a PDF at `public/resume-sample.pdf` and the hero CTA will serve it from `/resume-sample.pdf`.

## Files

```
portfolio/
├── src/
│   ├── app/
│   │   ├── layout.tsx        # fonts + metadata
│   │   ├── page.tsx          # section composition
│   │   └── globals.css       # Tailwind v4 theme
│   ├── components/
│   │   ├── Hero.tsx
│   │   ├── Problem.tsx
│   │   ├── HowItWorks.tsx    # ASCII flow + 4-step grid
│   │   ├── Guarantee.tsx     # 6 anti-hallucination gates
│   │   ├── Demo.tsx          # Telegram-style mockup
│   │   ├── TechStack.tsx     # marquee
│   │   ├── Pricing.tsx
│   │   ├── About.tsx
│   │   ├── Footer.tsx
│   │   ├── Nav.tsx
│   │   ├── StatusWidget.tsx  # live UTC clock
│   │   └── ui/Button.tsx
│   └── lib/utils.ts
├── public/                    # add resume-sample.pdf here
├── package.json
├── tsconfig.json
├── next.config.ts
├── postcss.config.mjs
└── README.md
```

