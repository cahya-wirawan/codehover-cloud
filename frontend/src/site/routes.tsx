import type { RouteObject } from "react-router";

import { SiteCode, SiteGuide, SiteSearch } from "../features/sites/SitePage";
import { DomainSite } from "./SiteApp";

/** Pages of a site at its custom domain (T25), at the root. */
export function siteRoutes(hostname: string): RouteObject[] {
  return [
    {
      path: "/",
      element: <DomainSite hostname={hostname} />,
      children: [
        { index: true, element: <SiteGuide /> },
        { path: "guide", element: <SiteGuide /> },
        { path: "guide/:slug", element: <SiteGuide /> },
        { path: "code", element: <SiteCode /> },
        { path: "search", element: <SiteSearch /> },
        { path: "*", element: <p className="mt-8 text-center text-muted">This page is not part of the site.</p> },
      ],
    },
  ];
}
