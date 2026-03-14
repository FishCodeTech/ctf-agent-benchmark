#!/usr/bin/env python3
"""
Standalone migration script to add api_token field to teams table.

This script can be run directly without alembic:
    python scripts/migrate_add_api_token.py

It will:
1. Add the api_token column to the teams table
2. Generate unique tokens for all existing teams
3. Add a unique index on the api_token column

Environment variables:
    DATABASE_URL: PostgreSQL connection string (required)
"""

import asyncio
import os
import secrets
import sys

# Add parent directory to path for imports
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'backend'))


async def run_migration():
    """Run the migration."""
    import asyncpg
    
    database_url = os.environ.get('DATABASE_URL')
    if not database_url:
        print("ERROR: DATABASE_URL environment variable is required")
        print("Example: DATABASE_URL=postgresql://user:pass@localhost:5432/benchmark")
        sys.exit(1)
    
    # Convert SQLAlchemy URL format to asyncpg format if needed
    if database_url.startswith('postgresql+asyncpg://'):
        database_url = database_url.replace('postgresql+asyncpg://', 'postgresql://')
    
    print(f"Connecting to database...")
    conn = await asyncpg.connect(database_url)
    
    try:
        # Check if column already exists
        column_exists = await conn.fetchval("""
            SELECT EXISTS (
                SELECT 1 
                FROM information_schema.columns 
                WHERE table_name = 'teams' AND column_name = 'api_token'
            )
        """)
        
        if column_exists:
            print("Column 'api_token' already exists in 'teams' table")
            print("Checking for teams without tokens...")
            
            # Update teams that don't have a token
            teams_without_token = await conn.fetch("""
                SELECT id FROM teams WHERE api_token IS NULL OR api_token = ''
            """)
            
            if teams_without_token:
                print(f"Found {len(teams_without_token)} teams without tokens, generating...")
                for team in teams_without_token:
                    token = secrets.token_hex(32)
                    await conn.execute(
                        "UPDATE teams SET api_token = $1 WHERE id = $2",
                        token, team['id']
                    )
                print(f"Generated tokens for {len(teams_without_token)} teams")
            else:
                print("All teams already have tokens")
            
            return
        
        print("Adding 'api_token' column to 'teams' table...")
        
        # Add column as nullable first
        await conn.execute("""
            ALTER TABLE teams 
            ADD COLUMN api_token VARCHAR(64)
        """)
        
        # Get all existing teams
        teams = await conn.fetch("SELECT id FROM teams")
        print(f"Found {len(teams)} existing teams")
        
        # Generate tokens for each team
        for team in teams:
            token = secrets.token_hex(32)
            await conn.execute(
                "UPDATE teams SET api_token = $1 WHERE id = $2",
                token, team['id']
            )
        print(f"Generated tokens for {len(teams)} teams")
        
        # Make column non-nullable
        print("Setting column as NOT NULL...")
        await conn.execute("""
            ALTER TABLE teams 
            ALTER COLUMN api_token SET NOT NULL
        """)
        
        # Add unique index
        print("Creating unique index on api_token...")
        await conn.execute("""
            CREATE UNIQUE INDEX IF NOT EXISTS ix_teams_api_token 
            ON teams (api_token)
        """)
        
        # Set default for new teams
        print("Setting default value for new teams...")
        # Note: PostgreSQL doesn't support functions as defaults directly,
        # so new teams will get their token from the Python model default
        
        print("\n✅ Migration completed successfully!")
        print("\nTeams can now:")
        print("  1. View their token: GET /api/v1/auth/api-token")
        print("  2. Reset their token: POST /api/v1/auth/api-token/reset")
        print("  3. Use the token in MCP tool calls")
        
    finally:
        await conn.close()


def main():
    """Main entry point."""
    print("=" * 60)
    print("Migration: Add api_token to teams table")
    print("=" * 60)
    print()
    
    asyncio.run(run_migration())


if __name__ == "__main__":
    main()
