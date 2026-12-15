import Header from "@/components/Header";
import Footer from "@/components/Footer";

export const metadata = { title: "Security — Remap Studios" };

export default function SecurityPage() {
  return (
    <div className="min-h-screen">
      <Header />
      <main className="pt-24 sm:pt-32 pb-14 px-4 sm:px-6">
        <div className="max-w-3xl mx-auto space-y-6">
          <h1 className="heading-xl">Security</h1>
          <p className="mono text-xs text-highlight border border-highlight/40 p-3">
            DRAFT. [TODO: security review required before publishing]
          </p>
          <h2 className="heading-md">Current status</h2>
          <p className="body-lg">
            Remap Studios has not had an independent security audit. We do not hold SOC 2 or
            any other certification.
          </p>
          <h2 className="heading-md">How the app handles your files</h2>
          <p className="body-lg">
            [TODO: describe, based on code review, where model files are read and written.
            Describe any network calls.]
          </p>
          <h2 className="heading-md">Report a vulnerability</h2>
          <p className="body-lg">
            Email{" "}
            <a href="mailto:remapstudios@gmail.com" className="underline">remapstudios@gmail.com</a>
            {" "}[TODO: replace with security contact]
          </p>
        </div>
      </main>
      <Footer />
    </div>
  );
}
