// Package topics knows the topics that come with the app.
package topics

// Topic is a subject that comes with the app.
type Topic struct {
	ID   string
	Name string
}

var all = []Topic{
	{ID: "go", Name: "Go"},
	{ID: "rust", Name: "Rust"},
	{ID: "zig", Name: "Zig"},
}

// Names gives the name of each topic.
func Names() []string {
	names := make([]string, 0, len(all))
	for _, t := range all {
		names = append(names, t.Name)
	}
	return names
}
