package arcade;

import java.net.URI;
import java.net.http.HttpClient;
import java.net.http.HttpRequest;
import java.net.http.HttpResponse;

/** Container healthcheck (the image has no curl): java -cp /app/app.jar arcade.HealthCheck */
public class HealthCheck {
    public static void main(String[] args) {
        try {
            int status = HttpClient.newHttpClient()
                    .send(HttpRequest.newBuilder(URI.create("http://127.0.0.1:8080/health")).build(),
                            HttpResponse.BodyHandlers.discarding())
                    .statusCode();
            System.exit(status == 200 ? 0 : 1);
        } catch (Exception e) {
            System.exit(1);
        }
    }
}
