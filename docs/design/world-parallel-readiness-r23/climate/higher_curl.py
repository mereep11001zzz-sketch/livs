"""Higher-degree compatible mean circulation; pressure projection unchanged."""
from quadrature_flux import QuadraturePV
from product_transport import ReducedPV,MatchedMoment
class CubicQuadrature(QuadraturePV):degree=3
class CubicProduct(ReducedPV):degree=3
class CubicMoment(MatchedMoment):degree=3
