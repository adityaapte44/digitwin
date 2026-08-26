import type { LiveEvent } from "@/lib/types";

const WS_URL = process.env.NEXT_PUBLIC_WS_URL ?? "ws://localhost:8000";

export class LiveFeedClient {
  private socket: WebSocket | null = null;
  private reconnectAttempt = 0;
  private closedByUser = false;

  constructor(
    private projectId: string,
    private onEvent: (event: LiveEvent) => void
  ) {}

  connect(): void {
    this.closedByUser = false;
    const socket = new WebSocket(`${WS_URL}/ws/live/${this.projectId}`);
    this.socket = socket;

    socket.onopen = () => {
      this.reconnectAttempt = 0;
    };
    socket.onmessage = (event) => {
      try {
        this.onEvent(JSON.parse(event.data) as LiveEvent);
      } catch {
        // ignore malformed frames
      }
    };
    socket.onclose = () => {
      if (this.closedByUser) return;
      const delay = Math.min(1000 * 2 ** this.reconnectAttempt, 15000);
      this.reconnectAttempt += 1;
      setTimeout(() => this.connect(), delay);
    };
    socket.onerror = () => socket.close();
  }

  disconnect(): void {
    this.closedByUser = true;
    this.socket?.close();
    this.socket = null;
  }
}
