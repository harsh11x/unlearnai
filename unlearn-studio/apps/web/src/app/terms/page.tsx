import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata = { title: "Terms of Service — Remap Studios" };

export default function TermsPage() {
  return (
    <div className="min-h-screen">
      <Header />
      <main className="pt-24 sm:pt-32 pb-14 px-4 sm:px-6">
        <div className="max-w-3xl mx-auto space-y-6">
          <h1 className="heading-xl">Terms of Service</h1>
          <p className="mono text-xs text-highlight border border-highlight/40 p-3">
            DRAFT. [TODO: legal review required before publishing]
          </p>
          <p className="body-lg">
            The desktop app is in early access and is provided as is, without warranty.
            Optimized models may lose accuracy or behave differently. You are responsible for
            checking any model before you use it.
          </p>
          <h2 className="heading-md">Licence and use</h2>
          <p className="body-lg">[TODO: licence terms for the app and for your outputs]</p>
          <h2 className="heading-md">Model licences</h2>
          <p className="body-lg">
            Base models have their own licences. You must follow them.
            [TODO: legal review]
          </p>
          <h2 className="heading-md">Limitation of liability</h2>
          <p className="body-lg">[TODO: legal review]</p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
