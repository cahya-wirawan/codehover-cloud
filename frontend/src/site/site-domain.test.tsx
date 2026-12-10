import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";
import { createMemoryRouter, RouterProvider } from "react-router";

import { siteRoutes } from "./routes";

const SITE = { address: "o/demo", project: "demo", repository: "o/demo", commit_sha: "c".repeat(40), visibility: "public", generated: true, published_at: "2026-11-21T00:00:00Z", license: null };
const INDEX = {
  overview: { overview: "Overview", status: "generated", key_concepts: [], reading_order: [] },
  pages: [{ slug: "flow", title: "How it works", section: "", ordinal: 1, purpose: "", status: "written", check_status: "supported", provenance: {} }],
};

function serve(replies: Record<string, unknown>, asked: string[]) {
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: string | URL | Request) => {
      const url = typeof input === "string" ? input : input.toString();
      asked.push(url);
      const body = replies[url];
      return body === undefined
        ? new Response(JSON.stringify({ error: { code: "NOT_FOUND", message: "x", request_id: null, retryable: false, details: {} } }), { status: 404 })
        : new Response(JSON.stringify(body));
    }),
  );
}

function renderAt(path: string, hostname = "docs.example.org") {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <RouterProvider router={createMemoryRouter(siteRoutes(hostname), { initialEntries: [path] })} />
    </QueryClientProvider>,
  );
}

test("a custom domain shows its site at the root, with links that stay on the domain", async () => {
  const asked: string[] = [];
  serve(
    {
      "/api/v1/domains/lookup?domain=docs.example.org": { owner: "o", project: "demo" },
      "/api/v1/published/o/demo": SITE,
      "/api/v1/published/o/demo/variants": { items: [{ language: "en", published: true }] },
      "/api/v1/published/o/demo/guide": INDEX,
    },
    asked,
  );
  renderAt("/");
  expect(await screen.findByRole("button", { name: /How it works/ })).toBeInTheDocument();
  expect(screen.getByRole("link", { name: "Code" })).toHaveAttribute("href", "/code");
  expect(screen.getByRole("link", { name: "Search" })).toHaveAttribute("href", "/search");
  expect(screen.getByRole("link", { name: "Guide" })).toHaveAttribute("href", "/");
  // Nothing signs in or reads the account on a customer's domain.
  expect(asked.some((url) => url.includes("/me") || url.includes("/auth/"))).toBe(false);
  fireEvent.click(screen.getByRole("link", { name: "Search" }));
  await waitFor(() => expect(screen.getByRole("link", { name: "Search" })).toHaveAttribute("aria-current", "page"));
  expect(screen.getByRole("button", { name: "Search" })).toBeInTheDocument();
});

test("a domain that serves no site says so", async () => {
  serve({}, []);
  renderAt("/", "unknown.example.org");
  expect(await screen.findByRole("heading", { name: "No site here" })).toBeInTheDocument();
});

afterEach(() => vi.unstubAllGlobals());
