#include <stdio.h>

int main(void) {
    int n, t[100], sum = 0, found = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &t[i]);
        sum += t[i];
    }
    double avg = 1.0 * sum / n;
    for (int i = 0; i < n; i++) {
        if (t[i] > avg) {
            printf("%d ", i + 1);
            found = 1;
        }
    }
    if (!found) printf("none");
    printf("\n");
    return 0;
}
