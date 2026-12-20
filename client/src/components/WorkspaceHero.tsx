export function WorkspaceHero({ eyebrow, title, subtitle }: { eyebrow: string; title: string; subtitle: string }) {
  return (
    <section className="workspace-hero relative isolate overflow-hidden rounded-[28px] px-6 py-9 sm:px-10 sm:py-12 lg:px-12">
      <div className="relative z-10 max-w-[660px]">
        <p className="mb-4 flex items-center gap-2.5 text-[11px] font-bold tracking-[0.19em] text-[#e9bd79]">
          <span className="h-px w-7 bg-[#d9aa65]" />{eyebrow}
        </p>
        <h1 className="font-serif text-[clamp(2.25rem,4.5vw,3.65rem)] font-bold leading-[1.1] tracking-[-0.035em] text-[#fffaf0]">{title}</h1>
        <p className="mt-4 max-w-lg text-[15px] leading-relaxed text-[#d4dce5] sm:text-base">{subtitle}</p>
      </div>
      <div aria-hidden="true" className="hero-art pointer-events-none absolute inset-y-0 right-0 hidden w-[37%] items-center justify-center md:flex">
        <svg viewBox="0 0 360 260" className="h-full max-h-[290px] w-full" fill="none">
          <g stroke="#e3b56f" strokeWidth="0.8" opacity=".36">
            {[85, 105, 125, 145, 165, 185].map(r => <circle key={r} cx="210" cy="128" r={r} />)}
          </g>
          <g transform="rotate(-8 190 130)" stroke="#eac68c" strokeWidth="1.3" strokeLinejoin="round">
            <path d="M127 34h104l27 29v157H127z" fill="#22344a" />
            <path d="M231 34v29h27M139 45h79M139 204h106" opacity=".65" />
            <path d="M150 151h82M150 162h82M150 173h65M150 184h73" opacity=".6" />
            <path d="M190 65v65m-20 0h40m-31-5h22m-48-38 37-12 37 12m-65 0-11 25h23zm56 0-11 25h23z" />
            <circle cx="190" cy="76" r="3" fill="#eac68c" />
          </g>
          <g fill="#eac68c"><circle cx="91" cy="71" r="2" /><circle cx="286" cy="170" r="2" /><circle cx="105" cy="201" r="1.5" /></g>
        </svg>
      </div>
    </section>
  );
}
