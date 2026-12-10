import { useQuery } from "@tanstack/react-query";

import { ApiError } from "../lib/api/client";
import { api } from "../lib/api/resources";
import { FixedSite } from "../features/sites/fixedSite";
import { SitePage } from "../features/sites/SitePage";

/** A public site at its own custom domain (T25). The domain names the site (`/domains/lookup`); nothing
 * here signs in or reads private data, and no session cookie is ever sent to this origin. */
export function DomainSite({ hostname }: { hostname: string }) {
  const found = useQuery({ queryKey: ["domain-site", hostname], queryFn: () => api.domainSite(hostname), retry: false });
  return (
    <main id="main" tabIndex={-1} className="mx-auto w-full max-w-[1440px] px-4 py-8 outline-none sm:px-8">
      {found.data ? (
        <FixedSite.Provider value={found.data}>
          <SitePage />
        </FixedSite.Provider>
      ) : found.isError ? (
        <section aria-labelledby="site-title" className="mx-auto mt-16 max-w-md text-center">
          <h1 id="site-title" className="text-[22px] leading-8 font-semibold">No site here</h1>
          <p className="mt-2 text-muted">
            {found.error instanceof ApiError && found.error.status === 404
              ? "This domain does not serve a published site right now."
              : "The site could not be loaded."}
          </p>
        </section>
      ) : (
        <p role="status" className="mt-16 text-center text-muted">Loading…</p>
      )}
    </main>
  );
}
