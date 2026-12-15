import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata = { title: "Privacy Policy — Remap Studios" };

export default function PrivacyPage() {
  return (
    <div className="min-h-screen">
      <Header />
      <main className="pt-24 sm:pt-32 pb-14 px-4 sm:px-6">
        <div className="max-w-3xl mx-auto space-y-6">
          <h1 className="heading-xl">Privacy Policy</h1>
          <p className="mono text-xs text-highlight border border-highlight/40 p-3">
            DRAFT. [TODO: legal review required before publishing]
          </p>
          <p className="body-lg">
            This page describes what data the Remap Studios website and desktop app collect.
          </p>
          <h2 className="heading-md">Website</h2>
          <p className="body-lg">[TODO: list analytics, cookies, and hosting provider, if any]</p>
          <h2 className="heading-md">Desktop app</h2>
          <p className="body-lg">
            [TODO: confirm what the app sends over the network, if anything. Model files are processed
            on your machine as far as the code shows. Confirm before publishing.]
          </p>
          <h2 className="heading-md">Contact</h2>
          <p className="body-lg">
            <a href="mailto:remapstudios@gmail.com" className="underline">remapstudios@gmail.com</a>
            {" "}[TODO: replace with project email]
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
