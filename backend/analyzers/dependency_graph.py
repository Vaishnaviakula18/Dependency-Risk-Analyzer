from concurrent.futures import ThreadPoolExecutor


def classify(total, high_or_critical):
    if total == 0:
        return "SAFE"             # no known vulnerabilities
    if high_or_critical == 0:
        return "LOW"              # known vulnerabilities, none rated high/critical
    if high_or_critical <= 2:
        return "MEDIUM"           # 1-2 high/critical vulnerabilities
    return "HIGH"                 # 3 or more high/critical vulnerabilities


def build_dependency_report(dependencies, checker, max_workers=8):
    """Check every dependency (several at once) and return one row per package."""

    def analyze(dep):
        row = {"name": dep["name"], "version": dep["version"]}
        try:
            result = checker(dep["name"], dep["version"])
        except Exception as error:
            row.update(
                risk_level="UNKNOWN",
                high_or_critical_vulnerabilities=None,
                total_vulnerabilities=None,
                vulnerability_ids=[],
                error=f"Lookup failed: {type(error).__name__}",
            )
            return row

        row.update(
            risk_level=classify(result["total"], result["high_or_critical"]),
            high_or_critical_vulnerabilities=result["high_or_critical"],
            total_vulnerabilities=result["total"],
            vulnerability_ids=result["ids"],
        )
        return row

    with ThreadPoolExecutor(max_workers=max_workers) as pool:
        return list(pool.map(analyze, dependencies))  # keeps the original order
