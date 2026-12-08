INSERT INTO tenants (name) VALUES ('legal'), ('procurement'), ('finance')
ON CONFLICT DO NOTHING;