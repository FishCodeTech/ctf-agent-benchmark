"""Add api_token field to teams table for MCP authentication.

Revision ID: 001_add_api_token
Revises: 
Create Date: 2026-01-13

This migration adds the api_token field to the teams table.
The api_token is used for authenticating MCP tool calls from agents.
Each team has a unique, fixed token that must be passed with every MCP request.
"""
from typing import Sequence, Union
import secrets

from alembic import op
import sqlalchemy as sa


# revision identifiers, used by Alembic.
revision: str = '001_add_api_token'
down_revision: Union[str, None] = None
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def generate_api_token() -> str:
    """Generate a unique API token."""
    return secrets.token_hex(32)


def upgrade() -> None:
    """Add api_token column to teams table."""
    # Add the column as nullable first
    op.add_column(
        'teams',
        sa.Column('api_token', sa.String(64), nullable=True)
    )
    
    # Generate tokens for existing teams
    connection = op.get_bind()
    teams_table = sa.table(
        'teams',
        sa.column('id', sa.UUID),
        sa.column('api_token', sa.String(64)),
    )
    
    # Get all existing teams
    teams = connection.execute(sa.select(teams_table.c.id)).fetchall()
    
    # Update each team with a unique token
    for team in teams:
        connection.execute(
            teams_table.update()
            .where(teams_table.c.id == team[0])
            .values(api_token=generate_api_token())
        )
    
    # Now make the column non-nullable and add unique constraint
    op.alter_column('teams', 'api_token', nullable=False)
    op.create_index('ix_teams_api_token', 'teams', ['api_token'], unique=True)


def downgrade() -> None:
    """Remove api_token column from teams table."""
    op.drop_index('ix_teams_api_token', table_name='teams')
    op.drop_column('teams', 'api_token')
