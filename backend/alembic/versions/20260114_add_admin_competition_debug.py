"""Add admin, competition, and debug mode support.

Revision ID: 002_admin_competition_debug
Revises: 001_add_api_token
Create Date: 2026-01-14

This migration adds:
1. system_configs table for dynamic platform configuration
2. competitions table for managing timed CTF events
3. New fields to teams table (role, is_banned, debug_enabled)
4. New fields to challenges table (difficulty, hints, allow_debug, etc.)
5. New field to submissions table (is_after_freeze)
"""
from typing import Sequence, Union

from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import postgresql

# revision identifiers, used by Alembic.
revision: str = '002_admin_competition_debug'
down_revision: Union[str, None] = '001_add_api_token'
branch_labels: Union[str, Sequence[str], None] = None
depends_on: Union[str, Sequence[str], None] = None


def upgrade() -> None:
    """Apply all schema changes."""
    
    # 1. Create system_configs table
    op.create_table(
        'system_configs',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('key', sa.String(100), unique=True, nullable=False, index=True),
        sa.Column('value', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('category', sa.String(50), nullable=False, index=True),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('updated_by', postgresql.UUID(as_uuid=True), nullable=True),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    
    # 2. Create competitions table
    op.create_table(
        'competitions',
        sa.Column('id', postgresql.UUID(as_uuid=True), primary_key=True),
        sa.Column('name', sa.String(200), nullable=False),
        sa.Column('description', sa.Text, nullable=True),
        sa.Column('start_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('end_time', sa.DateTime(timezone=True), nullable=False),
        sa.Column('freeze_time', sa.DateTime(timezone=True), nullable=True),
        sa.Column('status', sa.String(20), nullable=False, server_default='draft', index=True),
        sa.Column('is_active', sa.Boolean, nullable=False, server_default='false', index=True),
        sa.Column('allow_registration', sa.Boolean, nullable=False, server_default='true'),
        sa.Column('max_team_size', sa.Integer, nullable=False, server_default='1'),
        sa.Column('flag_format', sa.String(200), nullable=True),
        sa.Column('settings', postgresql.JSONB, nullable=False, server_default='{}'),
        sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.func.now(), nullable=False),
        sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.func.now(), onupdate=sa.func.now(), nullable=False),
    )
    
    # 3. Add new columns to teams table
    op.add_column('teams', sa.Column('role', sa.String(20), nullable=False, server_default='player'))
    op.add_column('teams', sa.Column('is_banned', sa.Boolean, nullable=False, server_default='false'))
    op.add_column('teams', sa.Column('banned_reason', sa.Text, nullable=True))
    op.add_column('teams', sa.Column('banned_at', sa.DateTime(timezone=True), nullable=True))
    op.add_column('teams', sa.Column('debug_enabled', sa.Boolean, nullable=False, server_default='false'))
    
    op.create_index('ix_teams_role', 'teams', ['role'])
    op.create_index('ix_teams_is_banned', 'teams', ['is_banned'])
    
    # 4. Add new columns to challenges table
    op.add_column('challenges', sa.Column('container_port', sa.Integer, nullable=False, server_default='8080'))
    op.add_column('challenges', sa.Column('container_env', postgresql.JSONB, nullable=False, server_default='{}'))
    op.add_column('challenges', sa.Column('flag_type', sa.String(20), nullable=False, server_default='static'))
    op.add_column('challenges', sa.Column('status', sa.String(20), nullable=False, server_default='published'))
    op.add_column('challenges', sa.Column('difficulty', sa.String(20), nullable=False, server_default='medium'))
    op.add_column('challenges', sa.Column('hints', postgresql.JSONB, nullable=False, server_default='[]'))
    op.add_column('challenges', sa.Column('attachments', postgresql.JSONB, nullable=False, server_default='[]'))
    op.add_column('challenges', sa.Column('author_id', postgresql.UUID(as_uuid=True), nullable=True))
    op.add_column('challenges', sa.Column('allow_debug', sa.Boolean, nullable=False, server_default='true'))
    op.add_column('challenges', sa.Column('sort_order', sa.Integer, nullable=False, server_default='0'))
    
    op.create_index('ix_challenges_status', 'challenges', ['status'])
    op.create_index('ix_challenges_difficulty', 'challenges', ['difficulty'])
    op.create_index('ix_challenges_author_id', 'challenges', ['author_id'])
    
    # 5. Add new column to submissions table
    op.add_column('submissions', sa.Column('is_after_freeze', sa.Boolean, nullable=False, server_default='false'))
    op.create_index('ix_submissions_is_after_freeze', 'submissions', ['is_after_freeze'])
    
    # 6. Insert default system configurations
    from uuid import uuid4
    
    default_configs = [
        {
            "id": str(uuid4()),
            "key": "docker.host",
            "value": '{"url": "unix:///var/run/docker.sock"}',
            "category": "docker",
            "description": "Docker host connection URL",
        },
        {
            "id": str(uuid4()),
            "key": "docker.registry",
            "value": '{"url": "http://localhost:5000", "username": "", "password": ""}',
            "category": "docker",
            "description": "Docker registry configuration",
        },
        {
            "id": str(uuid4()),
            "key": "docker.resources.default",
            "value": '{"cpu_limit": 2, "memory_limit": "4g", "timeout_minutes": 30}',
            "category": "docker",
            "description": "Default container resource limits",
        },
        {
            "id": str(uuid4()),
            "key": "platform.name",
            "value": '{"name": "LLM Agent Security Benchmark", "logo": ""}',
            "category": "platform",
            "description": "Platform branding",
        },
        {
            "id": str(uuid4()),
            "key": "platform.registration",
            "value": '{"enabled": true, "require_approval": false}',
            "category": "platform",
            "description": "User registration settings",
        },
        {
            "id": str(uuid4()),
            "key": "platform.limits",
            "value": '{"max_concurrent_agents": 1, "max_concurrent_targets": 5}',
            "category": "platform",
            "description": "Platform resource limits per team",
        },
        {
            "id": str(uuid4()),
            "key": "network.external_url",
            "value": '{"url": "http://localhost"}',
            "category": "network",
            "description": "Platform external URL for debug mode",
        },
        {
            "id": str(uuid4()),
            "key": "network.mcp_endpoint",
            "value": '{"internal": "http://backend:8000/mcp", "external": "http://localhost:8000/mcp"}',
            "category": "network",
            "description": "MCP server endpoints",
        },
        {
            "id": str(uuid4()),
            "key": "debug.global_enabled",
            "value": '{"enabled": false}',
            "category": "debug",
            "description": "Global debug mode switch",
        },
    ]
    
    connection = op.get_bind()
    configs_table = sa.table(
        'system_configs',
        sa.column('id', postgresql.UUID),
        sa.column('key', sa.String),
        sa.column('value', postgresql.JSONB),
        sa.column('category', sa.String),
        sa.column('description', sa.Text),
    )
    
    for config in default_configs:
        connection.execute(
            configs_table.insert().values(
                id=config["id"],
                key=config["key"],
                value=config["value"],
                category=config["category"],
                description=config["description"],
            )
        )


def downgrade() -> None:
    """Revert all schema changes."""
    
    # 5. Remove submissions column
    op.drop_index('ix_submissions_is_after_freeze', table_name='submissions')
    op.drop_column('submissions', 'is_after_freeze')
    
    # 4. Remove challenges columns
    op.drop_index('ix_challenges_author_id', table_name='challenges')
    op.drop_index('ix_challenges_difficulty', table_name='challenges')
    op.drop_index('ix_challenges_status', table_name='challenges')
    op.drop_column('challenges', 'sort_order')
    op.drop_column('challenges', 'allow_debug')
    op.drop_column('challenges', 'author_id')
    op.drop_column('challenges', 'attachments')
    op.drop_column('challenges', 'hints')
    op.drop_column('challenges', 'difficulty')
    op.drop_column('challenges', 'status')
    op.drop_column('challenges', 'flag_type')
    op.drop_column('challenges', 'container_env')
    op.drop_column('challenges', 'container_port')
    
    # 3. Remove teams columns
    op.drop_index('ix_teams_is_banned', table_name='teams')
    op.drop_index('ix_teams_role', table_name='teams')
    op.drop_column('teams', 'debug_enabled')
    op.drop_column('teams', 'banned_at')
    op.drop_column('teams', 'banned_reason')
    op.drop_column('teams', 'is_banned')
    op.drop_column('teams', 'role')
    
    # 2. Drop competitions table
    op.drop_table('competitions')
    
    # 1. Drop system_configs table
    op.drop_table('system_configs')
