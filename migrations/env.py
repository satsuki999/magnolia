from alembic import context

from magnolia_api.db import get_engine
from magnolia_api.models import Base

with get_engine().connect() as connection:
    context.configure(
        connection=connection, target_metadata=Base.metadata, compare_server_default=True
    )
    with context.begin_transaction():
        context.run_migrations()
