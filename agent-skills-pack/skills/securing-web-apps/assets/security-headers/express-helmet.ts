// Express + helmet baseline with per-request CSP nonce, body limits, rate limiting, and safe errors.
import express from "express";
import helmet from "helmet";
import crypto from "node:crypto";
import rateLimit from "express-rate-limit";

const app = express();
app.disable("x-powered-by");
app.set("trust proxy", 1); // exactly the number of trusted proxies in front of the app
app.use(express.json({ limit: "100kb" }));

app.use((req, res, next) => {
  res.locals.nonce = crypto.randomBytes(16).toString("base64");
  next();
});

app.use(
  helmet({
    contentSecurityPolicy: {
      useDefaults: false,
      directives: {
        defaultSrc: ["'self'"],
        scriptSrc: ["'self'", (_req, res: any) => `'nonce-${res.locals.nonce}'`, "'strict-dynamic'"],
        styleSrc: ["'self'"],
        imgSrc: ["'self'", "data:"],
        connectSrc: ["'self'"],
        fontSrc: ["'self'"],
        objectSrc: ["'none'"],
        baseUri: ["'none'"],
        formAction: ["'self'"],
        frameAncestors: ["'none'"],
        upgradeInsecureRequests: [],
      },
    },
    strictTransportSecurity: { maxAge: 63072000, includeSubDomains: true, preload: true },
    referrerPolicy: { policy: "strict-origin-when-cross-origin" },
    crossOriginOpenerPolicy: { policy: "same-origin" },
  }),
);

app.use("/auth/", rateLimit({ windowMs: 60_000, limit: 10, standardHeaders: "draft-8", legacyHeaders: false }));

// ...routes...

// Fail-closed, generic error handler (OWASP A10)
app.use((err: unknown, req: express.Request, res: express.Response, _next: express.NextFunction) => {
  const requestId = crypto.randomUUID();
  console.error(JSON.stringify({ level: "error", requestId, path: req.path, err: String(err) }));
  res.status(500).json({ error: "Something went wrong", requestId });
});

export default app;
