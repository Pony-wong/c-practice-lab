#include <stdio.h>

int main(void) {
    int n;
    scanf("%d", &n);
    if (n < 0 && n > 100) {
        printf("error\n");
    } else if (n <= 20) {
        printf("low\n");
    } else if (n < 80) {
        printf("ok\n");
    } else {
        printf("high\n");
    }
    return 0;
}
