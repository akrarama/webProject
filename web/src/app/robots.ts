import { MetadataRoute } from "next";
export default function robots(): MetadataRoute.Robots {
  return {
    rules: {
      userAgent: "*",
      allow: "/",
      disallow: [
        "/admin",
        "/account",
        "/my-courses",
        "/favorites",
        "/assistant",
      ],
    },
    sitemap:
      (process.env.FRONTEND_ORIGIN || "http://localhost:3000") + "/sitemap.xml",
  };
}
