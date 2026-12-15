export type SoundKind = "buy" | "short" | "alert";

let audioCtx: AudioContext | null = null;
let unlockInstalled = false;

function getAudioContext(): AudioContext | null {
  if (typeof window === "undefined") return null;
  const Ctor =
    window.AudioContext ??
    (window as unknown as { webkitAudioContext?: typeof AudioContext })
      .webkitAudioContext;
  if (!Ctor) return null;
  if (!audioCtx || audioCtx.state === "closed") {
    audioCtx = new Ctor();
  }
  return audioCtx;
}

export async function unlockAudio(): Promise<boolean> {
  const ctx = getAudioContext();
  if (!ctx) return false;
  try {
    if (ctx.state === "suspended") {
      await ctx.resume();
    }
    return ctx.state === "running";
  } catch {
    return false;
  }
}

export function installAudioUnlock(): () => void {
  if (typeof window === "undefined" || unlockInstalled) return () => {};
  unlockInstalled = true;
  const onGesture = () => {
    void unlockAudio().then((ready) => {
      if (ready) detach();
    });
  };
  const detach = () => {
    window.removeEventListener("pointerdown", onGesture, true);
    window.removeEventListener("keydown", onGesture, true);
  };
  window.addEventListener("pointerdown", onGesture, true);
  window.addEventListener("keydown", onGesture, true);
  return detach;
}

const CHIMES: Record<SoundKind, readonly number[]> = {
  // Đi lên rõ rệt cho BUY, đi xuống cho SHORT để phân biệt bằng tai ngay lập tức.
  buy: [523.25, 659.25, 783.99],
  short: [783.99, 659.25, 523.25],
  alert: [880, 1046.5],
};

export async function playEntrySound(kind: SoundKind = "buy"): Promise<boolean> {
  const ctx = getAudioContext();
  if (!ctx) return false;
  try {
    if (ctx.state === "suspended") {
      await ctx.resume();
    }
    if (ctx.state !== "running") return false;
    const notes = CHIMES[kind];
    const now = ctx.currentTime + 0.015;
    notes.forEach((freq, idx) => {
      const start = now + idx * 0.11;
      const duration = idx === notes.length - 1 ? 0.34 : 0.16;

      const osc = ctx.createOscillator();
      const gain = ctx.createGain();
      osc.type = kind === "alert" ? "sine" : "triangle";
      osc.frequency.setValueAtTime(freq, start);

      gain.gain.setValueAtTime(0.0001, start);
      gain.gain.exponentialRampToValueAtTime(0.18, start + 0.018);
      gain.gain.exponentialRampToValueAtTime(0.0001, start + duration);

      osc.connect(gain);
      gain.connect(ctx.destination);
      osc.start(start);
      osc.stop(start + duration + 0.02);
    });
    return true;
  } catch {
    return false;
  }
}

export function browserNotificationPermission():
  | NotificationPermission
  | "unsupported" {
  if (typeof window === "undefined" || !("Notification" in window)) {
    return "unsupported";
  }
  return Notification.permission;
}

export async function requestBrowserNotifications(): Promise<
  NotificationPermission | "unsupported"
> {
  if (typeof window === "undefined" || !("Notification" in window)) {
    return "unsupported";
  }
  if (Notification.permission === "default") {
    try {
      return await Notification.requestPermission();
    } catch {
      return Notification.permission;
    }
  }
  return Notification.permission;
}

export function sendBrowserNotification(
  title: string,
  body: string,
  tag?: string,
  onClick?: () => void,
): boolean {
  if (
    typeof window === "undefined" ||
    !("Notification" in window) ||
    Notification.permission !== "granted"
  ) {
    return false;
  }
  try {
    const notice = new Notification(title, {
      body,
      tag,
      silent: true, // Âm thanh do Web Audio đảm nhiệm đồng bộ để kiểm soát bật/tắt
    });
    notice.onclick = () => {
      window.focus();
      onClick?.();
      notice.close();
    };
    return true;
  } catch {
    return false;
  }
}
