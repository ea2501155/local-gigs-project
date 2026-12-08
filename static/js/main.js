const filterForm = document.querySelector('form[aria-label="Filter gigs"]');

if (filterForm) {
  const search = new URLSearchParams(window.location.search);
  const hasFilters = ["q", "genre", "venue", "date"].some(name => search.get(name)?.trim());

  if (hasFilters) {
    const clearLink = document.createElement("a");
    clearLink.href = filterForm.action;
    clearLink.textContent = "Clear search and filters";
    clearLink.className = "w-auto";
    filterForm.append(clearLink);
  }

  const feed = filterForm.closest("section");
  const gigCount = feed.querySelectorAll(".gig-card").length;
  const resultCount = document.createElement("p");
  resultCount.textContent = gigCount === 1 ? "1 gig found" : `${gigCount} gigs found`;
  filterForm.after(resultCount);

  if (gigCount > 0) {
    const backToTop = document.createElement("a");
    backToTop.href = "#feed";
    backToTop.textContent = "Back to top";
    backToTop.className = "btn btn-brand-outline mt-3";
    feed.append(backToTop);
  }
}
