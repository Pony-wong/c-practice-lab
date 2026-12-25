#include <stdio.h>

int main(void) {
    int n, t[100];
    scanf("%d", &n);
    for (int i = 0; i < n; i++) {
        scanf("%d", &t[i]);
    }
    int max = t[0];
    for (int i = 1; i < n; i++) {
        if (t[i] > max) {
            max = t[i];
        }
    }
    printf("%d\n", max);
    return 0;
}
