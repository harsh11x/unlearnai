export default function Footer() {
  return (
    <footer className="site-footer">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 py-10 sm:py-12">
        <div className="grid grid-cols-1 sm:grid-cols-2 md:grid-cols-5 gap-8 sm:gap-10">
          {/* Brand */}
          <div className="sm:col-span-2 md:col-span-2">
            <div className="mb-6">
              <div className="flex items-center gap-4 sm:gap-5">
                <img src="/logo.png" alt="Remap Studios" className="h-16 w-16 object-contain invert mix-blend-screen sm:h-20 sm:w-20" />
                <h3 className="font-display font-black text-4xl sm:text-5xl tracking-tighter text-text leading-none">
                  REMAP<br />STUDIOS
                </h3>
              </div>
            </div>
            <p className="body-sm max-w-sm mb-4">
              Make your pretrained model smaller.
              Desktop app. Early access.
            </p>
            <div className="flex gap-4">
              <a href="/downloads" className="text-text-subtle hover:text-text transition-colors no-underline text-sm py-1">
                Downloads
              </a>
              <a href="mailto:remapstudios@gmail.com" className="text-text-subtle hover:text-text transition-colors no-underline text-sm py-1">
                Contact
              </a>
            </div>
          </div>

          {/* Product */}
          <div>
            <h4 className="font-display font-semibold text-sm mb-3 text-text">Product</h4>
            <ul className="space-y-1 list-none">
              <li><a href="/#story" className="body-sm no-underline transition-colors inline-block py-1">How it works</a></li>
              <li><a href="/#inside" className="body-sm no-underline transition-colors inline-block py-1">Inside a model</a></li>
              <li><a href="/#system" className="body-sm no-underline transition-colors inline-block py-1">System map</a></li>
              <li><a href="/#benchmarks" className="body-sm no-underline transition-colors inline-block py-1">Benchmarks</a></li>
              <li><a href="/#pricing" className="body-sm no-underline transition-colors inline-block py-1">Pricing</a></li>
              <li><a href="/downloads" className="body-sm no-underline transition-colors inline-block py-1">Download</a></li>
            </ul>
          </div>

          {/* Resources */}
          <div>
            <h4 className="font-display font-semibold text-sm mb-3 text-text">Resources</h4>
            <ul className="space-y-1 list-none">
              <li><a href="/docs" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Documentation</a></li>
              <li><a href="/docs#installation" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Installation Guide</a></li>
              <li><a href="/downloads" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Downloads</a></li>
            </ul>
          </div>

          {/* Company */}
          <div>
            <h4 className="font-display font-semibold text-sm mb-3 text-text">Company</h4>
            <ul className="space-y-1 list-none">
              <li><a href="/about" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">About</a></li>
              <li><a href="/about#research" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Research</a></li>
              <li><a href="/careers" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Careers</a></li>
              <li><a href="mailto:remapstudios@gmail.com" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Contact</a></li>
              <li><a href="mailto:remapstudios@gmail.com" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Enterprise</a></li>
              <li><a href="/pricing" className="body-sm no-underline hover:text-text transition-colors inline-block py-1">Pricing</a></li>
            </ul>
          </div>
        </div>

        <hr className="divider my-8" />

        <div className="flex flex-col sm:flex-row items-center justify-between gap-4">
          <p className="body-sm">&copy; 2026 Remap Studios. All rights reserved.</p>
          <div className="flex flex-wrap justify-center gap-4 sm:gap-6">
            <a href="/privacy" className="body-sm no-underline hover:text-text transition-colors py-1">Privacy Policy</a>
            <a href="/terms" className="body-sm no-underline hover:text-text transition-colors py-1">Terms of Service</a>
            <a href="/security" className="body-sm no-underline hover:text-text transition-colors py-1">Security</a>
          </div>
        </div>
      </div>
    </footer>
  );
}
