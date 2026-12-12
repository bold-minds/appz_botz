package features_test

import (
	"context"
	"encoding/json"
	"io"
	"net"
	"net/http"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
	"testing"
	"time"

	"github.com/cucumber/godog"
	"github.com/stretchr/testify/require"
)

// dish is a recipe as the recipes program sends it.
type dish struct {
	Name        string `json:"name"`
	Ingredients int    `json:"ingredients"`
}

// kitchen is one scenario's view of the running recipes program, and the last answer it gave.
type kitchen struct {
	base   string
	status int
	body   []byte
}

func (k *kitchen) call(ctx context.Context, method, path, body string) (int, []byte, error) {
	req, err := http.NewRequestWithContext(ctx, method, k.base+path, strings.NewReader(body))
	if err != nil {
		return 0, nil, err
	}
	req.Header.Set("Content-Type", "application/json")
	res, err := http.DefaultClient.Do(req)
	if err != nil {
		return 0, nil, err
	}
	defer res.Body.Close()
	read, err := io.ReadAll(res.Body)
	return res.StatusCode, read, err
}

func (k *kitchen) inTheCatalog(ctx context.Context, name string) error {
	_, body, err := k.call(ctx, http.MethodGet, "/api/catalog", "")
	require.NoError(godog.T(ctx), err)
	var listed []dish
	require.NoError(godog.T(ctx), json.Unmarshal(body, &listed))
	require.Contains(godog.T(ctx), names(listed), name)
	return nil
}

func (k *kitchen) youSave(ctx context.Context, name string) error {
	var err error
	k.status, k.body, err = k.call(ctx, http.MethodPost, "/api/recipes", `{"recipe":"`+strings.ToLower(name)+`"}`)
	return err
}

func (k *kitchen) theAnswerIs(ctx context.Context, status int, name string, count int, again string) error {
	t := godog.T(ctx)
	require.Equal(t, status, k.status, string(k.body))
	var got dish
	require.NoError(t, json.Unmarshal(k.body, &got))
	require.Equal(t, dish{Name: name, Ingredients: count}, got)
	_, body, err := k.call(ctx, http.MethodGet, "/api/recipes", "")
	require.NoError(t, err)
	var box []dish
	require.NoError(t, json.Unmarshal(body, &box))
	require.Contains(t, names(box), again)
	return nil
}

func names(dishes []dish) []string {
	out := make([]string, 0, len(dishes))
	for _, d := range dishes {
		out = append(out, d.Name)
	}
	return out
}

// startRecipes builds and starts the recipes program on a free port and gives its address.
func startRecipes(t *testing.T) string {
	bin := filepath.Join(t.TempDir(), "recipes")
	if out, err := exec.Command("go", "build", "-o", bin, "../cmd/recipes").CombinedOutput(); err != nil {
		t.Fatalf("build recipes: %v\n%s", err, out)
	}
	l, err := net.Listen("tcp", "127.0.0.1:0")
	require.NoError(t, err)
	port := strconv.Itoa(l.Addr().(*net.TCPAddr).Port)
	require.NoError(t, l.Close())
	cmd := exec.Command(bin)
	cmd.Env = append(os.Environ(), "PORT="+port)
	require.NoError(t, cmd.Start())
	t.Cleanup(func() { _ = cmd.Process.Kill() })
	base := "http://127.0.0.1:" + port
	require.Eventually(t, func() bool {
		res, err := http.Get(base + "/api/catalog")
		if err == nil {
			res.Body.Close()
		}
		return err == nil
	}, 10*time.Second, 50*time.Millisecond)
	return base
}

func TestFeatures(t *testing.T) {
	base := startRecipes(t)
	suite := godog.TestSuite{
		ScenarioInitializer: func(sc *godog.ScenarioContext) {
			k := &kitchen{base: base}
			sc.Given(`^(.+) is in the catalog$`, k.inTheCatalog)
			sc.When(`^you save (.+)$`, k.youSave)
			sc.Then(`^the answer is (\d+) with (.+) and its (\d+) ingredients, and (.+) is in your recipe box$`, k.theAnswerIs)
		},
		Options: &godog.Options{Format: "pretty", Paths: []string{"save_recipe.feature"}, Strict: true, TestingT: t},
	}
	if suite.Run() != 0 {
		t.Fatal("the scenarios failed")
	}
}
