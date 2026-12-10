// Package api is the app's HTTP API.
package api

import "github.com/gofiber/fiber/v3"

const webOrigin = "https://app.example.com"

// New gives the API with its routes.
func New() *fiber.App {
	app := fiber.New()
	app.Use(func(c fiber.Ctx) error {
		if c.Get("Origin") == webOrigin {
			c.Set("Access-Control-Allow-Origin", webOrigin)
		}
		return c.Next()
	})
	app.Get("/api/ping", ping)
	return app
}

func ping(c fiber.Ctx) error {
	return c.JSON(fiber.Map{"ok": true})
}
