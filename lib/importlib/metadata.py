"""importlib.metadata where no package is installed: a program is compiled from its own files."""
class PackageNotFoundError(ModuleNotFoundError):
    """The package was not found."""
    def __str__(self): return f"No package metadata was found for {self.name}"
    @property
    def name(self): n, = self.args; return n
def distribution(distribution_name):
    if not distribution_name: raise ValueError("A distribution name is required.")
    raise PackageNotFoundError(distribution_name)
def metadata(distribution_name): return distribution(distribution_name).metadata
def version(distribution_name): return distribution(distribution_name).version
def files(distribution_name): return distribution(distribution_name).files
def requires(distribution_name): return distribution(distribution_name).requires
def distributions(**kwargs): return iter(())
def entry_points(**params): return ()
def packages_distributions(): return {}
