from .conversion import ConversionRepository
from .notification import NotificationRepository
from .feature import FeatureRepository
from .user import UserRepository
from .patent_search import PatentSearchRepository
from .saved_search import SavedSearchRepository

conversions = ConversionRepository()
notifications = NotificationRepository()
features = FeatureRepository()
users = UserRepository()
patent_searches = PatentSearchRepository()
saved_searches = SavedSearchRepository()
