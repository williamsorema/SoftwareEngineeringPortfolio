from sqlalchemy import Column, Integer, String, Text, ForeignKey, DateTime
from datetime import datetime
from clients.azure_sql import Base

# Prompt Category
class PromptCategory(Base):
    __tablename__ = "PromptCategory"

    CategoryID = Column(Integer, primary_key=True, autoincrement=True)
    Name = Column(String(255), nullable=False)
    DisplayOrder = Column(Integer, nullable=False)

    def __repr__(self):
        return f"<PromptCategory(CategoryID={self.CategoryID}, Name='{self.Name}', DisplayOrder={self.DisplayOrder})>"

# Prompt Subcategory
class PromptSubcategory(Base):
    __tablename__ = "PromptSubcategory"

    SubcategoryID = Column(Integer, primary_key=True, autoincrement=True)
    CategoryID    = Column(Integer, ForeignKey("PromptCategory.CategoryID"), nullable=False)
    Name          = Column(String(150), nullable=False)
    DisplayOrder  = Column(Integer, nullable=False)

    def __repr__(self):
        return f"<PromptSubcategory(SubcategoryID={self.SubcategoryID}, Name='{self.Name}', CategoryID={self.CategoryID})>"