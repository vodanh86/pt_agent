import "dotenv/config";
import express, { Request, Response } from "express";
import axios from "axios";
import { Zalo, ThreadType, LoginQRCallbackEventType, type API, type Message, type LoginQRCallbackEvent } from "zca-js";
import * as fs from "fs";
import * as path from "path";

const PORT = process.env.PORT || 3001;
const FASTAPI_URL = process.env.FASTAPI_URL || "http://localhost:8000";
const CREDS_FILE = path.resolve(process.env.COOKIE_FILE || "./credentials.json");
const GATEWAY_SECRET = process.env.GATEWAY_SECRET || "changeme";

const app = express();
app.use(express.json());

// /qr and /health are public — no secret needed
const PUBLIC_PATHS = ["/qr", "/health"];
app.use((req, res, next) => {
  if (PUBLIC_PATHS.includes(req.path)) return next();
  if (req.headers["x-gateway-secret"] !== GATEWAY_SECRET) {
    res.status(401).json({ error: "Unauthorized" });
    return;
  }
  next();
});

let zaloApi: API | null = null;
let currentQRImage: string | null = null; // base64 PNG

interface SavedCredentials {
  cookie: any[];
  imei: string;
  userAgent: string;
}

function isValidCredentials(c: unknown): c is SavedCredentials {
  return (
    !!c &&
    typeof c === "object" &&
    "cookie" in c &&
    Array.isArray((c as any).cookie) &&
    "imei" in c &&
    "userAgent" in c
  );
}

async function doLogin() {
  const zalo = new Zalo();

  if (fs.existsSync(CREDS_FILE)) {
    const saved = JSON.parse(fs.readFileSync(CREDS_FILE, "utf-8"));
    if (isValidCredentials(saved)) {
      console.log("Restoring session from saved credentials...");
      try {
        zaloApi = await zalo.login(saved);
        console.log("Session restored.");
        return;
      } catch {
        console.log("Credentials expired, falling back to QR login...");
      }
    }
  }

  console.log(`Open http://localhost:${PORT}/qr in your browser to scan the QR code`);

  zaloApi = await zalo.loginQR(
    {},
    (event: LoginQRCallbackEvent) => {
      if (event.type === LoginQRCallbackEventType.QRCodeGenerated) {
        currentQRImage = event.data.image; // base64 PNG from zca-js
        console.log(`New QR generated — open http://localhost:${PORT}/qr to scan`);
      }
    }
  );

  currentQRImage = null;
  const ctx = zaloApi.getContext();
  const saved: SavedCredentials = {
    cookie: ctx.cookie.toJSON()?.cookies as any[],
    imei: ctx.imei,
    userAgent: ctx.userAgent,
  };
  fs.writeFileSync(CREDS_FILE, JSON.stringify(saved, null, 2), "utf-8");
  console.log("Login successful. Credentials saved.");
}

function startListener() {
  if (!zaloApi) return;

  zaloApi.listener.on("message", async (msg: Message) => {
    try {
      const data = msg.data;
      const content =
        typeof data.content === "string"
          ? data.content
          : (data.content as any)?.title ?? JSON.stringify(data.content);

      await axios.post(
        `${FASTAPI_URL}/api/inbound/message`,
        {
          id: String(data.msgId),
          thread_id: msg.threadId,
          sender_id: String(data.uidFrom),
          content,
          media_url: (data.content as any)?.thumb ?? null,
          media_type: String(data.msgType),
          timestamp: new Date(Number(data.ts)).toISOString(),
          is_group: msg.type === ThreadType.Group,
        },
        { headers: { "x-gateway-secret": GATEWAY_SECRET } }
      );
    } catch (err) {
      console.error("Failed to forward message to FastAPI:", err);
    }
  });

  zaloApi.listener.start();
  console.log("Zalo listener started.");
}

// GET /qr — serve QR code as PNG image for browser scanning
app.get("/qr", (_req: Request, res: Response) => {
  if (zaloApi) {
    res.send(`<html><body style="background:#fff;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
      <div style="text-align:center">
        <h2 style="font-family:sans-serif;color:#22c55e">✅ Đã đăng nhập Zalo</h2>
        <p style="font-family:sans-serif;color:#666">Gateway đang kết nối và lắng nghe tin nhắn.</p>
      </div></body></html>`);
    return;
  }
  if (!currentQRImage) {
    res.send(`<html><body style="background:#fff;display:flex;align-items:center;justify-content:center;height:100vh;margin:0">
      <div style="text-align:center;font-family:sans-serif">
        <p>Đang tạo QR...</p>
        <script>setTimeout(()=>location.reload(),2000)</script>
      </div></body></html>`);
    return;
  }
  // currentQRImage is base64 PNG — strip data URI prefix if present
  const base64 = currentQRImage.replace(/^data:image\/png;base64,/, "");
  res.send(`<html><body style="background:#fff;display:flex;flex-direction:column;align-items:center;justify-content:center;height:100vh;margin:0;font-family:sans-serif">
    <h2>Scan để đăng nhập Zalo</h2>
    <img src="data:image/png;base64,${base64}" style="width:280px;height:280px;border:1px solid #eee;border-radius:8px" />
    <p style="color:#666;margin-top:12px">Trang tự động reload khi QR hết hạn</p>
    <script>setTimeout(()=>location.reload(),20000)</script>
  </body></html>`);
});

app.post("/send", async (req: Request, res: Response) => {
  if (!zaloApi) {
    res.status(503).json({ error: "Zalo not connected" });
    return;
  }
  const { thread_id, message, is_group } = req.body;
  if (!thread_id || !message) {
    res.status(400).json({ error: "thread_id and message are required" });
    return;
  }
  try {
    const result = await zaloApi.sendMessage(
      { msg: message },
      thread_id,
      is_group ? ThreadType.Group : ThreadType.User
    );
    res.json({ ok: true, result });
  } catch (err) {
    const msg = err instanceof Error ? err.message : String(err);
    console.error("Send failed:", msg);
    res.status(500).json({ ok: false, error: msg });
  }
});

app.get("/health", (_req: Request, res: Response) => {
  res.json({ ok: true, connected: zaloApi !== null });
});

async function main() {
  // Start HTTP server first so /qr is accessible during login
  app.listen(PORT, () => {
    console.log(`Zalo gateway listening on port ${PORT}`);
  });
  await doLogin();
  startListener();
}

main().catch(console.error);
