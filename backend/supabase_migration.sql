-- Supabase migration script for recipe_feedback table
-- Run this in your Supabase SQL editor

CREATE TABLE IF NOT EXISTS recipe_feedback (
    id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
    created_at TIMESTAMPTZ DEFAULT NOW() NOT NULL,
    
    -- Request data
    text TEXT NOT NULL,
    transcript TEXT,
    platform VARCHAR(20) NOT NULL,
    mode VARCHAR(20) NOT NULL,
    cheats BOOLEAN NOT NULL,
    
    -- Match status
    match_status VARCHAR(50) NOT NULL, -- no_match, missing_slots, llm_fallback, recipe_hit
    matched_recipe_id VARCHAR(100),
    
    -- Extracted data (JSONB for flexibility)
    extracted_slots JSONB,
    response_commands JSONB,
    response_questions JSONB,
    response_notes JSONB,
    
    -- Feedback and admin
    user_feedback VARCHAR(20), -- helpful, not_helpful
    admin_tags TEXT[],
    proposed_recipe JSONB,
    
    -- Resolution
    resolved BOOLEAN DEFAULT FALSE NOT NULL,
    resolved_at TIMESTAMPTZ
);

-- Create indexes for common queries
CREATE INDEX IF NOT EXISTS idx_recipe_feedback_match_status ON recipe_feedback(match_status);
CREATE INDEX IF NOT EXISTS idx_recipe_feedback_resolved ON recipe_feedback(resolved);
CREATE INDEX IF NOT EXISTS idx_recipe_feedback_created_at ON recipe_feedback(created_at DESC);

-- Enable Row Level Security (optional, adjust as needed)
ALTER TABLE recipe_feedback ENABLE ROW LEVEL SECURITY;

-- Policy: Allow service role to do everything (for admin operations)
CREATE POLICY "Service role can do everything"
    ON recipe_feedback
    FOR ALL
    TO service_role
    USING (true)
    WITH CHECK (true);

-- Policy: Allow anon role to insert (for feedback logging)
CREATE POLICY "Anon can insert feedback"
    ON recipe_feedback
    FOR INSERT
    TO anon
    WITH CHECK (true);

-- Policy: Allow anon role to update their own feedback (for user feedback endpoint)
-- Note: This requires request_id matching, which we'll handle in application logic
CREATE POLICY "Anon can update feedback"
    ON recipe_feedback
    FOR UPDATE
    TO anon
    USING (true)
    WITH CHECK (true);

