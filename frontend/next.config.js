/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  // Static export — produces a fully static `out/` directory that any
  // static file server (or our FastAPI process) can serve. Removes the
  // need for a Node-side `next start` process in production / on Replit.
  //
  // Safe here because every page in this app is a Client Component
  // (no server actions, no `getServerSideProps`, no API routes that
  // run on the Next server). The only "server" is the FastAPI backend.
  output: "export",
  // Trailing slashes are required for deep links to work when the static
  // export is served by a process that doesn't rewrite URLs to
  // /<page>/index.html automatically.
  trailingSlash: true,
  // Skip the Next.js image optimization API — it needs a Node server.
  images: { unoptimized: true },
};

module.exports = nextConfig;
