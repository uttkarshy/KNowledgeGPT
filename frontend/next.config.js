/** @type {import('next').NextConfig} */
const nextConfig = {
  reactStrictMode: true,
  output: "standalone",
  async rewrites() {
    const api = process.env.NEXT_PUBLIC_API_BASE_URL || (process.env.NODE_ENV === "development" ? "http://localhost:8000" : "");
    if (!api) return [];
    return [
      {
        source: "/api/backend/:path*",
        destination: `${api}/api/:path*`,
      },
    ];
  },
};
module.exports = nextConfig;
