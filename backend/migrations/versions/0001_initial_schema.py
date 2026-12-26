"""initial schema

Revision ID: 0001
Revises: 
"""
from alembic import op
import sqlalchemy as sa


revision = '0001'
down_revision = None
branch_labels = None
depends_on = None


def upgrade() -> None:
    op.create_table('matches',
    sa.Column('id', sa.String(length=36), nullable=False),
    sa.Column('team_a', sa.String(length=60), nullable=False),
    sa.Column('team_b', sa.String(length=60), nullable=False),
    sa.Column('status', sa.String(length=20), server_default='live', nullable=False),
    sa.Column('current_game', sa.Integer(), server_default='1', nullable=False),
    sa.Column('last_seq', sa.BigInteger(), server_default='0', nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('current_game >= 1', name=op.f('ck_matches_current_game')),
    sa.CheckConstraint('last_seq >= 0', name=op.f('ck_matches_last_seq')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_matches'))
    )
    op.create_table('users',
    sa.Column('email', sa.String(length=254), nullable=False),
    sa.Column('name', sa.String(length=50), nullable=False),
    sa.Column('password_hash', sa.String(length=100), nullable=False),
    sa.Column('role', sa.String(length=5), server_default='fan', nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("role IN ('fan', 'admin')", name=op.f('ck_users_role')),
    sa.CheckConstraint('email = lower(email)', name=op.f('ck_users_email_lowercase')),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_users')),
    sa.UniqueConstraint('email', name=op.f('uq_users_email'))
    )
    op.create_table('chat_messages',
    sa.Column('match_id', sa.String(length=36), nullable=False),
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('text', sa.String(length=280), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('char_length(btrim(text)) > 0', name=op.f('ck_chat_messages_text_not_blank')),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_chat_messages_match_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_chat_messages_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_chat_messages'))
    )
    op.create_index(op.f('ix_chat_messages_match_id_created_at'), 'chat_messages', ['match_id', 'created_at'], unique=False)
    op.create_table('innings',
    sa.Column('match_id', sa.String(length=36), nullable=False),
    sa.Column('game_no', sa.Integer(), nullable=False),
    sa.Column('innings_no', sa.Integer(), nullable=False),
    sa.Column('batting_team', sa.String(length=60), nullable=False),
    sa.Column('bowling_team', sa.String(length=60), nullable=False),
    sa.Column('runs', sa.Integer(), server_default='0', nullable=False),
    sa.Column('wickets', sa.Integer(), server_default='0', nullable=False),
    sa.Column('legal_balls', sa.Integer(), server_default='0', nullable=False),
    sa.Column('target', sa.Integer(), nullable=True),
    sa.Column('status', sa.String(length=20), server_default='live', nullable=False),
    sa.Column('striker', sa.String(length=60), nullable=True),
    sa.Column('non_striker', sa.String(length=60), nullable=True),
    sa.Column('bowler', sa.String(length=60), nullable=True),
    sa.Column('free_hit', sa.Boolean(), server_default='false', nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint('innings_no IN (1, 2)', name=op.f('ck_innings_innings_no')),
    sa.CheckConstraint('legal_balls BETWEEN 0 AND 120', name=op.f('ck_innings_legal_balls')),
    sa.CheckConstraint('runs >= 0', name=op.f('ck_innings_runs')),
    sa.CheckConstraint('wickets BETWEEN 0 AND 10', name=op.f('ck_innings_wickets')),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_innings_match_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_innings')),
    sa.UniqueConstraint('id', 'match_id', name=op.f('uq_innings_id_match_id')),
    sa.UniqueConstraint('match_id', 'game_no', 'innings_no', name=op.f('uq_innings_match_id_game_no_innings_no'))
    )
    op.create_table('balls',
    sa.Column('match_id', sa.String(length=36), nullable=False),
    sa.Column('innings_id', sa.Uuid(), nullable=False),
    sa.Column('seq', sa.BigInteger(), nullable=False),
    sa.Column('over_no', sa.Integer(), nullable=False),
    sa.Column('ball_in_over', sa.Integer(), nullable=False),
    sa.Column('is_legal', sa.Boolean(), nullable=False),
    sa.Column('batter', sa.String(length=60), nullable=False),
    sa.Column('non_striker', sa.String(length=60), nullable=False),
    sa.Column('bowler', sa.String(length=60), nullable=False),
    sa.Column('runs_bat', sa.Integer(), server_default='0', nullable=False),
    sa.Column('runs_extra', sa.Integer(), server_default='0', nullable=False),
    sa.Column('extra_type', sa.String(length=10), nullable=True),
    sa.Column('wicket_type', sa.String(length=10), nullable=True),
    sa.Column('dismissed', sa.String(length=60), nullable=True),
    sa.Column('score_runs', sa.Integer(), nullable=False),
    sa.Column('score_wickets', sa.Integer(), nullable=False),
    sa.Column('legal_balls_after', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("extra_type IN ('wide', 'no_ball', 'bye', 'leg_bye')", name=op.f('ck_balls_extra_type')),
    sa.CheckConstraint("is_legal = (extra_type IS NULL OR extra_type NOT IN ('wide', 'no_ball'))", name=op.f('ck_balls_legality')),
    sa.CheckConstraint("wicket_type IN ('bowled', 'caught', 'lbw', 'run_out', 'stumped')", name=op.f('ck_balls_wicket_type')),
    sa.CheckConstraint('ball_in_over BETWEEN 0 AND 6', name=op.f('ck_balls_ball_in_over')),
    sa.CheckConstraint('over_no BETWEEN 1 AND 20', name=op.f('ck_balls_over_no')),
    sa.CheckConstraint('runs_bat BETWEEN 0 AND 6', name=op.f('ck_balls_runs_bat')),
    sa.CheckConstraint('runs_extra >= 0', name=op.f('ck_balls_runs_extra')),
    sa.CheckConstraint('seq > 0', name=op.f('ck_balls_seq')),
    sa.ForeignKeyConstraint(['innings_id', 'match_id'], ['innings.id', 'innings.match_id'], name=op.f('fk_balls_innings_id_match_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['match_id'], ['matches.id'], name=op.f('fk_balls_match_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_balls')),
    sa.UniqueConstraint('match_id', 'seq', name=op.f('uq_balls_match_id_seq'))
    )
    op.create_index(op.f('ix_balls_innings_id_over_no_seq'), 'balls', ['innings_id', 'over_no', 'seq'], unique=False)
    op.create_table('predictions',
    sa.Column('user_id', sa.Uuid(), nullable=False),
    sa.Column('innings_id', sa.Uuid(), nullable=False),
    sa.Column('over_no', sa.Integer(), nullable=False),
    sa.Column('bucket', sa.String(length=4), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("bucket IN ('0-5', '6-10', '11+')", name=op.f('ck_predictions_bucket')),
    sa.CheckConstraint('over_no BETWEEN 1 AND 20', name=op.f('ck_predictions_over_no')),
    sa.ForeignKeyConstraint(['innings_id'], ['innings.id'], name=op.f('fk_predictions_innings_id'), ondelete='CASCADE'),
    sa.ForeignKeyConstraint(['user_id'], ['users.id'], name=op.f('fk_predictions_user_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_predictions')),
    sa.UniqueConstraint('user_id', 'innings_id', 'over_no', name=op.f('uq_predictions_user_id_innings_id_over_no'))
    )
    op.create_index(op.f('ix_predictions_innings_id_over_no'), 'predictions', ['innings_id', 'over_no'], unique=False)
    op.create_table('ai_commentary',
    sa.Column('ball_id', sa.Uuid(), nullable=False),
    sa.Column('text', sa.String(length=300), nullable=True),
    sa.Column('source', sa.String(length=10), nullable=True),
    sa.Column('status', sa.String(length=10), server_default='pending', nullable=False),
    sa.Column('attempts', sa.Integer(), server_default='0', nullable=False),
    sa.Column('next_attempt_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("source IN ('gemini', 'template')", name=op.f('ck_ai_commentary_source')),
    sa.CheckConstraint("status <> 'done' OR (text IS NOT NULL AND source IS NOT NULL)", name=op.f('ck_ai_commentary_done_has_text')),
    sa.CheckConstraint("status IN ('pending', 'done', 'failed')", name=op.f('ck_ai_commentary_status')),
    sa.CheckConstraint('attempts >= 0', name=op.f('ck_ai_commentary_attempts')),
    sa.ForeignKeyConstraint(['ball_id'], ['balls.id'], name=op.f('fk_ai_commentary_ball_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_ai_commentary')),
    sa.UniqueConstraint('ball_id', name=op.f('uq_ai_commentary_ball_id'))
    )
    op.create_index(op.f('ix_ai_commentary_status_next_attempt_at'), 'ai_commentary', ['status', 'next_attempt_at'], unique=False)
    op.create_table('prediction_scores',
    sa.Column('prediction_id', sa.Uuid(), nullable=False),
    sa.Column('actual_runs', sa.Integer(), nullable=False),
    sa.Column('actual_bucket', sa.String(length=4), nullable=False),
    sa.Column('points', sa.Integer(), nullable=False),
    sa.Column('id', sa.Uuid(), nullable=False),
    sa.Column('created_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.Column('updated_at', sa.DateTime(timezone=True), server_default=sa.text('now()'), nullable=False),
    sa.CheckConstraint("actual_bucket IN ('0-5', '6-10', '11+')", name=op.f('ck_prediction_scores_actual_bucket')),
    sa.CheckConstraint('actual_runs >= 0', name=op.f('ck_prediction_scores_actual_runs')),
    sa.CheckConstraint('points IN (0, 3, 10)', name=op.f('ck_prediction_scores_points')),
    sa.ForeignKeyConstraint(['prediction_id'], ['predictions.id'], name=op.f('fk_prediction_scores_prediction_id'), ondelete='CASCADE'),
    sa.PrimaryKeyConstraint('id', name=op.f('pk_prediction_scores')),
    sa.UniqueConstraint('prediction_id', name=op.f('uq_prediction_scores_prediction_id'))
    )

    # The contract requires a match with id "demo". Team names are fictional.
    matches = sa.table("matches", sa.column("id"), sa.column("team_a"), sa.column("team_b"))
    op.bulk_insert(matches, [{"id": "demo", "team_a": "Madurai Meteors", "team_b": "Coastal Kings"}])


def downgrade() -> None:
    op.drop_table('prediction_scores')
    op.drop_index(op.f('ix_ai_commentary_status_next_attempt_at'), table_name='ai_commentary')
    op.drop_table('ai_commentary')
    op.drop_index(op.f('ix_predictions_innings_id_over_no'), table_name='predictions')
    op.drop_table('predictions')
    op.drop_index(op.f('ix_balls_innings_id_over_no_seq'), table_name='balls')
    op.drop_table('balls')
    op.drop_table('innings')
    op.drop_index(op.f('ix_chat_messages_match_id_created_at'), table_name='chat_messages')
    op.drop_table('chat_messages')
    op.drop_table('users')
    op.drop_table('matches')
