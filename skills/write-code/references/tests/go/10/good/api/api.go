// Package api is the app's HTTP API.
package api

import (
	"github.com/gofiber/fiber/v3"
	"github.com/gofiber/fiber/v3/middleware/cors"
)

// New gives the API with its routes.
func New() *fiber.App {
	app := fiber.New()
	app.Use(cors.New(cors.Config{AllowOrigins: []string{"https://app.example.com"}}))
	app.Get("/api/ping", ping)
	return app
}

func ping(c fiber.Ctx) error {
	return c.JSON(fiber.Map{"ok": true})
}
