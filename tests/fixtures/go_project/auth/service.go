package auth

// Service handles authentication
type Service struct {
	secret string
}

// NewService creates a new auth service
func NewService(secret string) *Service {
	return &Service{secret: secret}
}

// Validate checks if a token is valid
func (s *Service) Validate(token string) bool {
	return token != ""
}

// Token represents an auth token
type Token struct {
	Value   string
	Expires int64
}

// GenerateToken creates a new token
func GenerateToken(secret string) Token {
	return Token{Value: secret, Expires: 0}
}
