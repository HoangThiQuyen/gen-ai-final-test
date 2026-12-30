import { NextResponse, type NextRequest } from "next/server";

/**
 * Optimistic check only: no cookie -> go to /login. It does NOT verify the JWT;
 * FastAPI checks it on every API call (and decides role/department from the DB).
 */
export function proxy(request: NextRequest) {
  const hasCookie = request.cookies.has("access_token");
  const { pathname, search } = request.nextUrl;
  if (!hasCookie && pathname !== "/login") {
    const url = new URL("/login", request.url);
    url.searchParams.set("next", pathname + search);
    return NextResponse.redirect(url);
  }
  if (hasCookie && pathname === "/login") {
    return NextResponse.redirect(new URL("/chat", request.url));
  }
  return NextResponse.next();
}

export const config = {
  // Pages only: skip the API rewrite, Next internals and static files.
  matcher: ["/((?!api|_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|ico)$).*)"],
};
