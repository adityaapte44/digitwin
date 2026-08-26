import { NextRequest, NextResponse } from "next/server";

// Real-shaped but minimal route guard: redirects to /login if the session
// cookie is absent. Does not validate the JWT itself (that happens
// server-side via get_current_user) — this is just a UX redirect, not the
// security boundary.
export function middleware(request: NextRequest) {
  const sessionToken = request.cookies.get("session_token");

  if (!sessionToken) {
    const loginUrl = new URL("/login", request.url);
    return NextResponse.redirect(loginUrl);
  }

  return NextResponse.next();
}

export const config = {
  matcher: ["/dashboard/:path*", "/twins/:path*", "/alerts/:path*", "/replay/:path*", "/settings/:path*"],
};
