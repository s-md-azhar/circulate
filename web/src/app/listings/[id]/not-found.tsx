import Link from "next/link";

export default function ListingNotFound() {
  return (
    <div className="mx-auto max-w-xl px-4 py-16 text-center">
      <h1 className="text-[20px] font-bold text-ink-strong">Listing not found</h1>
      <p className="mt-2 text-[14px] text-ink-secondary">
        This item may have been removed or the ID is invalid.
      </p>
      <Link
        href="/"
        className="mt-5 inline-flex h-10 items-center rounded-control bg-brand-red px-5 text-[14px] font-semibold text-white hover:bg-brand-red-hover"
      >
        Return to marketplace
      </Link>
    </div>
  );
}
