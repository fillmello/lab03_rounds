// Em produção (Vercel), API_PROXY_URL aponta para a API no Render. O Next.js repassa /api e /uploads
// para lá, então navegador, páginas e API ficam na mesma origem e o cookie de sessão (SameSite=Lax)
// continua sendo enviado. Sem a variável (desenvolvimento local), nada é reescrito.
const apiProxy = process.env.API_PROXY_URL?.replace(/\/+$/, "");

/** @type {import("next").NextConfig} */
const nextConfig = {
  async rewrites() {
    if (!apiProxy) return [];
    return [
      { source: "/api/:path*", destination: `${apiProxy}/api/:path*` },
      { source: "/uploads/:path*", destination: `${apiProxy}/uploads/:path*` },
    ];
  },
};

export default nextConfig;
