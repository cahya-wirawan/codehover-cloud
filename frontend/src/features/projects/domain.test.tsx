import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { fireEvent, render, screen, waitFor } from "@testing-library/react";

import { DomainPanel } from "./DomainPanel";

afterEach(() => vi.unstubAllGlobals());

const PENDING = {
  enabled: true,
  target: "sites.codehover.test",
  domain: {
    hostname: "docs.example.org", status: "pending", problem: null, txt_name: "_codehover-challenge.docs.example.org",
    txt_value: "codehover-verify=abc", target: "sites.codehover.test", serving: false, created_at: "2026-12-10T00:00:00Z",
    checked_at: null, verified_at: null, failing_since: null,
  },
};

function mount() {
  render(
    <QueryClientProvider client={new QueryClient({ defaultOptions: { queries: { retry: false } } })}>
      <DomainPanel projectId="p1" />
    </QueryClientProvider>,
  );
}

test("an admin adds a domain, sees the records to create and checks them", async () => {
  const sent: { method: string; url: string; body: unknown }[] = [];
  let state: unknown = { enabled: true, target: "sites.codehover.test", domain: null };
  vi.stubGlobal(
    "fetch",
    vi.fn(async (input: string | URL | Request, init?: RequestInit) => {
      const url = typeof input === "string" ? input : input.toString();
      if (url === "/api/v1/auth/csrf") return new Response(JSON.stringify({ csrf_token: "t" }));
      const method = init?.method ?? "GET";
      if (method !== "GET") sent.push({ method, url, body: init?.body ? JSON.parse(String(init.body)) : null });
      if (method === "PUT") state = PENDING;
      if (method === "POST")
        state = { ...PENDING, domain: { ...PENDING.domain, status: "active", serving: true, verified_at: "2026-12-10T00:01:00Z" } };
      return new Response(JSON.stringify(state));
    }),
  );
  mount();
  const field = await screen.findByLabelText("Domain");
  fireEvent.change(field, { target: { value: "docs.example.org" } });
  fireEvent.click(screen.getByRole("button", { name: "Add domain" }));
  expect(await screen.findByText("_codehover-challenge.docs.example.org")).toBeInTheDocument();
  expect(screen.getByText("codehover-verify=abc")).toBeInTheDocument();
  expect(screen.getByText("waiting for DNS records")).toBeInTheDocument();
  fireEvent.click(screen.getByRole("button", { name: "Check DNS records" }));
  expect(await screen.findByText("serving the site")).toBeInTheDocument();
  await waitFor(() =>
    expect(sent).toEqual([
      { method: "PUT", url: "/api/v1/projects/p1/domain", body: { hostname: "docs.example.org" } },
      { method: "POST", url: "/api/v1/projects/p1/domain/verify", body: null },
    ]),
  );
});

test("the panel stays hidden when the service offers no custom domains", async () => {
  vi.stubGlobal("fetch", vi.fn(async () => new Response(JSON.stringify({ enabled: false, target: null, domain: null }))));
  const { container } = render(
    <QueryClientProvider client={new QueryClient()}>
      <DomainPanel projectId="p1" />
    </QueryClientProvider>,
  );
  await waitFor(() => expect(container).toBeEmptyDOMElement());
});
