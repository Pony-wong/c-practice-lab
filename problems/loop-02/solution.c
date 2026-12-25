#include <stdio.h>

int main(void) {
    int n, x;
    int now = 0, best = 0;
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &x);
        if (x == 1) {
            now++;
        } else {
            now = 0;
        }
        if (now > best) {
            best = now;
        }
    }
    printf("%d\n", best);
    return 0;
}
