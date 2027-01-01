# Web application

Next.js interface: public site, company workspace, beanie design screen and platform admin panel. English by default, Turkish under `/tr`.

| Part | State |
|---|---|
| Beanie design screen: drawing, checks, sizes, package download | Works, calculated by the Knit Engine through the local API |
| Registration, login, companies, roles, team, invitations, projects, design versions, reference photos, machines, activity, account | Works, stored by the API. E-mails are only written to `output/mail` |
| Platform admin panel | **Demo.** Invented examples, kept only in the browser, in `src/demo` |
| Photo analysis, stitch editor, machine files | Planned; shown as planned |

Start the API first (see [the API](../api/README.md)), then from the repository root:

```bash
npx pnpm@12.31.0 --dir apps/web install
npx pnpm@12.31.0 --dir apps/web dev
```

Open `http://localhost:3000`. Use `localhost`, not `127.0.0.1`.

Checks: `typecheck`, `lint`, `test` and `build`, each run as `npx pnpm@12.31.0 --dir apps/web <name>`.

Texts live in `src/messages`. A test checks that both languages have the same ones.
