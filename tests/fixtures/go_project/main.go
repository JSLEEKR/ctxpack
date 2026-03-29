package main

import (
	"fmt"
	"github.com/example/testproject/auth"
)

// Main entry point for the application
func main() {
	svc := auth.NewService("secret")
	fmt.Println(svc.Validate("token"))
}

// Version returns the application version
func Version() string {
	return "1.0.0"
}
