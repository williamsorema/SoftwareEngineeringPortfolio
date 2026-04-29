from models.software import Software

class SoftwareService:
    def __init__(self, db_session=None):
        self.db_session = db_session

    def get_all_software(self):
        return self.db_session.query(Software).order_by(Software.DisplayOrder).all()
