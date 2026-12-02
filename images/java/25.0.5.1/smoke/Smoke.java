// Smoke test: a tiny app under production constraints, compiled with the JDK of the build variant and
// run on the JRE of the run variant.
//
// scripts/test runs it with --read-only, --tmpfs /tmp, --cap-drop ALL,
// --security-opt no-new-privileges and uid 65532. It serves HTTP on an unprivileged port, calls
// itself with the JDK's HTTP client, keeps state in a file under /tmp, and loads the trust store.
import com.sun.net.httpserver.HttpServer;
import java.io.IOException;
import java.net.InetSocketAddress;
import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;
import java.nio.file.Files;
import java.nio.file.Path;
import java.nio.file.StandardOpenOption;
import java.security.KeyStore;
import java.time.ZoneId;
import java.time.ZoneOffset;
import java.time.ZonedDateTime;
import javax.net.ssl.TrustManagerFactory;
import javax.net.ssl.X509TrustManager;

public class Smoke {
    static void check(boolean ok, String what) {
        if (!ok) {
            System.err.println("smoke FAILED: " + what);
            System.exit(1);
        }
    }

    static String status(String field) throws IOException {
        for (String line : Files.readAllLines(Path.of("/proc/self/status"))) {
            if (line.startsWith(field)) return line.split("\\s+")[1];
        }
        return "";
    }

    public static void main(String[] args) throws Exception {
        check(status("Uid:").equals("65532") && status("Gid:").equals("65532"), "must run as nonroot");

        TrustManagerFactory tmf = TrustManagerFactory.getInstance(TrustManagerFactory.getDefaultAlgorithm());
        tmf.init((KeyStore) null);
        int issuers = ((X509TrustManager) tmf.getTrustManagers()[0]).getAcceptedIssuers().length;
        check(issuers > 100, "trust store has " + issuers + " CAs");
        ZonedDateTime noon = ZonedDateTime.of(2026, 1, 15, 12, 0, 0, 0, ZoneOffset.UTC);
        check(noon.withZoneSameInstant(ZoneId.of("Europe/Madrid")).getHour() == 13, "time zones");

        Path log = Path.of("/tmp/hits.log");
        Files.writeString(log, "");
        HttpServer server = HttpServer.create(new InetSocketAddress("127.0.0.1", 8080), 0);
        server.createContext("/", exchange -> {
            Files.writeString(log, exchange.getRequestURI().getPath() + "\n", StandardOpenOption.APPEND);
            byte[] body = ("{\"ok\":true,\"hits\":" + Files.readAllLines(log).size() + "}").getBytes();
            exchange.getResponseHeaders().add("Content-Type", "application/json");
            exchange.sendResponseHeaders(200, body.length);
            exchange.getResponseBody().write(body);
            exchange.close();
        });
        server.start();
        HttpClient client = HttpClient.newHttpClient();
        String last = "";
        for (int i = 0; i < 3; i++) {
            HttpRequest request = HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/health")).build();
            last = client.send(request, HttpResponse.BodyHandlers.ofString()).body();
        }
        server.stop(0);
        check(last.equals("{\"ok\":true,\"hits\":3}"), "state: " + last);

        boolean readOnly = false;
        try {
            Files.writeString(Path.of("/app/should-fail"), "x");
        } catch (IOException e) {
            readOnly = true;
        }
        check(readOnly, "writing /app must fail on a read-only root filesystem");

        System.out.println("smoke ok: JRE " + Runtime.version() + ", http server and client, trust store, "
                + "time zones, files on read-only rootfs as uid 65532");
    }
}
