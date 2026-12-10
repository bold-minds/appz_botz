// Package api is the app's HTTP API.
package api

import "github.com/gofiber/fiber/v3"

// New gives the API with its routes.
func New() *fiber.App {
	app := fiber.New()
	app.Get("/api/greeting", greeting)
	return app
}

func greeting(c fiber.Ctx) error {
	name := c.Query("name", "friend")
	return c.JSON(fiber.Map{"greeting": "Hello, " + name})
}
